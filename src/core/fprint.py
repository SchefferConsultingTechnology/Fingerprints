# SPDX-License-Identifier: GPL-3.0-or-later
"""FprintBackend: the only module that talks to fprintd over D-Bus (Principle I).

All calls are asynchronous. Calls that can trigger a polkit password dialog have no
timeout, because fprintd answers only after the person types or cancels the password
(research.md R2).
"""

import logging
from collections.abc import Callable

from gi.repository import Gio, GLib

from .backend import BackendError, Callback, StatusListener
from .models import ReaderInfo
from .results import ResultKind, ScanType, classify_dbus_error

log = logging.getLogger("fingerprints.core")

BUS_NAME = "net.reactivated.Fprint"
MANAGER_PATH = "/net/reactivated/Fprint/Manager"
MANAGER_IFACE = "net.reactivated.Fprint.Manager"
DEVICE_IFACE = "net.reactivated.Fprint.Device"
PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"

DEFAULT_TIMEOUT = -1
NO_TIMEOUT = GLib.MAXINT

# fprintd docs: an empty username means "the user the client runs as" (research R6).
CURRENT_USER = ""


def _to_backend_error(error: GLib.Error) -> BackendError:
    name = Gio.DBusError.get_remote_error(error)
    if name:
        return BackendError(classify_dbus_error(name), name)
    return BackendError(ResultKind.UNKNOWN_ERROR, f"{error.domain}:{error.code}: {error.message}")


class FprintBackend:
    """fprintd on the system bus (or on an injected connection, for tests)."""

    def __init__(self, connection: Gio.DBusConnection | None = None):
        self._conn = connection
        self._waiting: list[tuple[Callable, Callback]] | None = None

    # ------------------------------------------------------------- plumbing

    def _with_connection(self, fn: Callable[[Gio.DBusConnection], None], cb: Callback) -> None:
        if self._conn is not None:
            fn(self._conn)
            return
        if self._waiting is not None:
            self._waiting.append((fn, cb))
            return
        self._waiting = [(fn, cb)]

        def on_bus(_source, result):
            waiting, self._waiting = self._waiting or [], None
            try:
                self._conn = Gio.bus_get_finish(result)
            except GLib.Error as error:
                err = _to_backend_error(error)
                for _fn, callback in waiting:
                    callback(err)
                return
            for pending, _cb in waiting:
                pending(self._conn)

        Gio.bus_get(Gio.BusType.SYSTEM, None, on_bus)

    def _call(
        self,
        path: str,
        interface: str,
        method: str,
        params: GLib.Variant | None,
        reply_type: str | None,
        cb: Callback,
        *,
        timeout: int = DEFAULT_TIMEOUT,
        convert: Callable[[GLib.Variant], object] | None = None,
    ) -> None:
        def finish(conn, result):
            try:
                value = conn.call_finish(result)
            except GLib.Error as error:
                err = _to_backend_error(error)
                log.debug("%s.%s failed: %s", interface, method, err.raw)
                cb(err)
                return
            cb(convert(value) if convert else None)

        def go(conn: Gio.DBusConnection):
            conn.call(
                BUS_NAME,
                path,
                interface,
                method,
                params,
                GLib.VariantType(reply_type) if reply_type else None,
                Gio.DBusCallFlags.NONE,
                timeout,
                None,
                finish,
            )

        self._with_connection(go, cb)

    def _device_call(
        self, dev: str, method: str, cb: Callback, *args: str, timeout=DEFAULT_TIMEOUT
    ):
        params = GLib.Variant("(" + "s" * len(args) + ")", args) if args else None
        self._call(dev, DEVICE_IFACE, method, params, None, cb, timeout=timeout)

    # ------------------------------------------------------------- contract

    def get_device(self, cb: Callback) -> None:
        self._call(
            MANAGER_PATH,
            MANAGER_IFACE,
            "GetDefaultDevice",
            None,
            "(o)",
            cb,
            convert=lambda v: v.unpack()[0],
        )

    def list_enrolled(self, dev: str, cb: Callback) -> None:
        def done(result):
            if isinstance(result, BackendError) and result.kind is ResultKind.NO_ENROLLED_PRINTS:
                result = []
            cb(result)

        self._call(
            dev,
            DEVICE_IFACE,
            "ListEnrolledFingers",
            GLib.Variant("(s)", (CURRENT_USER,)),
            "(as)",
            done,
            convert=lambda v: list(v.unpack()[0]),
        )

    def claim(self, dev: str, cb: Callback) -> None:
        self._device_call(dev, "Claim", cb, CURRENT_USER, timeout=NO_TIMEOUT)

    def release(self, dev: str, cb: Callback) -> None:
        self._device_call(dev, "Release", cb)

    def get_info(self, dev: str, cb: Callback) -> None:
        def convert(value: GLib.Variant) -> ReaderInfo:
            props = value.unpack()[0]
            stages = props.get("num-enroll-stages", -1)
            return ReaderInfo(
                name=props.get("name", ""),
                scan_type=ScanType.from_fprintd(props.get("scan-type", "")),
                enroll_stages=stages if isinstance(stages, int) and stages > 0 else None,
            )

        self._call(
            dev,
            PROPERTIES_IFACE,
            "GetAll",
            GLib.Variant("(s)", (DEVICE_IFACE,)),
            "(a{sv})",
            cb,
            convert=convert,
        )

    def enroll_start(self, dev: str, finger_id: str, cb: Callback) -> None:
        self._device_call(dev, "EnrollStart", cb, finger_id, timeout=NO_TIMEOUT)

    def enroll_stop(self, dev: str, cb: Callback) -> None:
        self._device_call(dev, "EnrollStop", cb)

    def verify_start(self, dev: str, finger_id: str, cb: Callback) -> None:
        self._device_call(dev, "VerifyStart", cb, finger_id, timeout=NO_TIMEOUT)

    def verify_stop(self, dev: str, cb: Callback) -> None:
        self._device_call(dev, "VerifyStop", cb)

    def delete_finger(self, dev: str, finger_id: str, cb: Callback) -> None:
        self._device_call(dev, "DeleteEnrolledFinger", cb, finger_id, timeout=NO_TIMEOUT)

    def delete_all(self, dev: str, cb: Callback) -> None:
        self._device_call(dev, "DeleteEnrolledFingers2", cb, timeout=NO_TIMEOUT)

    def connect_status(self, dev: str, on_status: StatusListener) -> Callable[[], None]:
        conn = self._conn
        if conn is None:  # cannot happen after a successful claim
            raise RuntimeError("connect_status called before any fprintd call")

        def handler(_conn, _sender, _path, _iface, signal, params, *_user_data):
            result, done = params.unpack()
            on_status("enroll" if signal == "EnrollStatus" else "verify", result, done)

        ids = [
            conn.signal_subscribe(
                BUS_NAME, DEVICE_IFACE, name, dev, None, Gio.DBusSignalFlags.NONE, handler
            )
            for name in ("EnrollStatus", "VerifyStatus")
        ]

        def disconnect() -> None:
            while ids:
                conn.signal_unsubscribe(ids.pop())

        return disconnect
