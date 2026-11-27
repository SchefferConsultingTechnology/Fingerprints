# SPDX-License-Identifier: GPL-3.0-or-later
"""A fake fprintd exported on a private test bus, using the official interface XML."""

import re
from pathlib import Path

import pytest
from gi.repository import Gio, GLib

DATA = Path(__file__).resolve().parents[1] / "data"
BUS_NAME = "net.reactivated.Fprint"
MANAGER_PATH = "/net/reactivated/Fprint/Manager"
DEVICE_PATH = "/net/reactivated/Fprint/Device/0"
DEVICE_IFACE = "net.reactivated.Fprint.Device"
FPRINT_ERROR = "net.reactivated.Fprint.Error."

REPLY_TYPES = {"GetDefaultDevice": "(o)", "GetDevices": "(ao)", "ListEnrolledFingers": "(as)"}
PROPERTY_TYPES = {
    "name": "s",
    "num-enroll-stages": "i",
    "scan-type": "s",
    "finger-present": "b",
    "finger-needed": "b",
}


def load_interface(filename: str, name: str) -> Gio.DBusInterfaceInfo:
    xml = (DATA / filename).read_text()
    # GMarkup supports neither DTDs nor entities: drop the DOCTYPE and the docs.
    xml = re.sub(r"<!DOCTYPE.*?\]>", "", xml, flags=re.S)
    xml = re.sub(r"<doc:doc>.*?</doc:doc>", "", xml, flags=re.S)
    return Gio.DBusNodeInfo.new_for_xml(xml).lookup_interface(name)


class FakeFprintd:
    def __init__(self, connection: Gio.DBusConnection):
        self.conn = connection
        self.calls: list[tuple[str, tuple]] = []
        self.errors: dict[str, str] = {}  # method -> D-Bus error name
        self.delays: dict[str, float] = {}  # method -> seconds
        self.device_path = DEVICE_PATH
        self.enrolled: list[str] = ["right-index-finger"]
        self.props = {
            "name": "Synaptics Sensors",
            "num-enroll-stages": 9,
            "scan-type": "press",
            "finger-present": False,
            "finger-needed": False,
        }
        self._ids: list[int] = []

    def start(self) -> None:
        manager = load_interface(
            "net.reactivated.Fprint.Manager.xml", "net.reactivated.Fprint.Manager"
        )
        device = load_interface("net.reactivated.Fprint.Device.xml", DEVICE_IFACE)
        self._ids.append(
            self.conn.register_object_with_closures2(
                MANAGER_PATH, manager, self._on_call, None, None
            )
        )
        self._ids.append(
            self.conn.register_object_with_closures2(
                DEVICE_PATH, device, self._on_call, self._on_get, None
            )
        )
        reply = self.conn.call_sync(
            "org.freedesktop.DBus",
            "/org/freedesktop/DBus",
            "org.freedesktop.DBus",
            "RequestName",
            GLib.Variant("(su)", (BUS_NAME, 4)),
            GLib.VariantType("(u)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )
        assert reply.unpack()[0] == 1, "could not own net.reactivated.Fprint"

    def stop(self) -> None:
        for reg in self._ids:
            self.conn.unregister_object(reg)

    def emit(self, signal: str, result: str, done: bool) -> None:
        self.conn.emit_signal(
            None, DEVICE_PATH, DEVICE_IFACE, signal, GLib.Variant("(sb)", (result, done))
        )

    def called(self, method: str) -> list[tuple]:
        return [args for name, args in self.calls if name == method]

    # ------------------------------------------------------------ handlers

    def _on_get(self, _conn, _sender, _path, _iface, prop):
        return GLib.Variant(PROPERTY_TYPES[prop], self.props[prop])

    def _on_call(self, _conn, _sender, _path, _iface, method, params, invocation):
        args = params.unpack()
        self.calls.append((method, args))

        def answer():
            if method in self.errors:
                invocation.return_dbus_error(self.errors[method], "fake fprintd error")
                return GLib.SOURCE_REMOVE
            invocation.return_value(self._reply(method))
            return GLib.SOURCE_REMOVE

        delay = self.delays.get(method, 0)
        if delay:
            GLib.timeout_add(int(delay * 1000), answer)
        else:
            answer()

    def _reply(self, method: str):
        if method == "GetDefaultDevice":
            return GLib.Variant("(o)", (self.device_path,))
        if method == "GetDevices":
            return GLib.Variant("(ao)", ([self.device_path],))
        if method == "ListEnrolledFingers":
            return GLib.Variant("(as)", (self.enrolled,))
        return None


def _connect(address: str) -> Gio.DBusConnection:
    return Gio.DBusConnection.new_for_address_sync(
        address,
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
        | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
        None,
        None,
    )


@pytest.fixture
def test_bus():
    bus = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
    bus.up()
    try:
        yield bus.get_bus_address()
    finally:
        bus.down()


@pytest.fixture
def client(test_bus):
    conn = _connect(test_bus)
    yield conn
    conn.close_sync(None)


@pytest.fixture
def fprintd(test_bus):
    server = FakeFprintd(_connect(test_bus))
    server.start()
    yield server
    server.stop()
    server.conn.close_sync(None)
