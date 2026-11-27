# SPDX-License-Identifier: GPL-3.0-or-later
"""Simulated reader with the same contract as the real one (Principle V)."""

from collections.abc import Callable, Iterable
from typing import Any

from gi.repository import GLib

from .backend import BackendError, Callback, StatusListener
from .models import ReaderInfo
from .results import (
    DBUS_SERVICE_UNKNOWN,
    ERROR_ALREADY_IN_USE,
    ERROR_CLAIM_DEVICE,
    ERROR_FINGER_ALREADY_ENROLLED,
    ERROR_NO_ACTION_IN_PROGRESS,
    ERROR_NO_ENROLLED_PRINTS,
    ERROR_NO_SUCH_DEVICE,
    RAW_ERROR_FOR_KIND,
    ResultKind,
    ScanType,
    classify_status,
)

FAKE_DEVICE = "/fake/Device/0"


class FakeBackend:
    """Scriptable fprintd stand-in. Answers arrive asynchronously on the GLib main loop.

    ``errors`` maps a method name (``"claim"``, ``"enroll_start"``…) to the ResultKind
    that method must fail with. ``calls`` records every method called, in order.
    """

    def __init__(
        self,
        *,
        name: str = "Fake Reader",
        scan_type: str = "press",
        enroll_stages: int = 9,
        enrolled: Iterable[str] = (),
        service_missing: bool = False,
        no_reader: bool = False,
        errors: dict[str, ResultKind] | None = None,
        enroll_script: list[str] | None = None,
        verify_script: list[str] | None = None,
        step_delay: float = 0.0,
    ):
        self.name = name
        self.scan_type = scan_type
        self.enroll_stages = enroll_stages
        self.enrolled: set[str] = set(enrolled)
        self.service_missing = service_missing
        self.no_reader = no_reader
        self.errors: dict[str, ResultKind] = dict(errors or {})
        self.enroll_script = enroll_script
        self.verify_script = verify_script
        self.step_delay = step_delay
        self.calls: list[str] = []
        self.claimed = False
        self.disconnected = False
        self._action: str | None = None
        self._action_finger: str | None = None
        self._script_source: int | None = None
        self._listeners: list[StatusListener] = []

    @classmethod
    def from_scenario(cls, name: str, *, interactive: bool = False) -> "FakeBackend":
        """Build a named scenario (contracts/backend.md). ``interactive`` adds human-like
        delays between touches."""
        if name not in SCENARIOS:
            raise ValueError(
                f"unknown fake reader scenario {name!r}; valid: {', '.join(sorted(SCENARIOS))}"
            )
        options = dict(SCENARIOS[name])
        if interactive:
            options.setdefault("step_delay", INTERACTIVE_DELAY)
        return cls(**options)

    # ----------------------------------------------------------------- helpers

    def _reply(self, cb: Callback, value: Any) -> None:
        def deliver():
            cb(value)
            return GLib.SOURCE_REMOVE

        GLib.idle_add(deliver)

    def _fail(self, cb: Callback, kind: ResultKind, raw: str | None = None) -> None:
        self._reply(cb, BackendError(kind, raw or RAW_ERROR_FOR_KIND.get(kind, f"fake.{kind}")))

    def _enter(self, method: str, cb: Callback, *, needs_claim: bool = False) -> bool:
        """Record the call and apply generic failures. Returns False if it already failed."""
        self.calls.append(method)
        if self.service_missing:
            self._fail(cb, ResultKind.SERVICE_MISSING, DBUS_SERVICE_UNKNOWN)
            return False
        if self.disconnected:
            self._fail(cb, ResultKind.DISCONNECTED, "fake.Disconnected")
            return False
        if method in self.errors:
            self._fail(cb, self.errors[method])
            return False
        if needs_claim and not self.claimed:
            self._fail(cb, ResultKind.UNKNOWN_ERROR, ERROR_CLAIM_DEVICE)
            return False
        return True

    def _stop_script(self) -> None:
        if self._script_source is not None:
            GLib.source_remove(self._script_source)
            self._script_source = None

    def _run_script(self, signal: str, script: list[str]) -> None:
        steps = list(script)

        def next_step():
            self._script_source = None
            if not steps or self._action != signal:
                return GLib.SOURCE_REMOVE
            status = steps.pop(0)
            kind = classify_status(status)
            done = kind.final or not steps
            if kind is ResultKind.ENROLL_COMPLETED and self._action_finger:
                self.enrolled.add(self._action_finger)
            if kind is ResultKind.DISCONNECTED:
                self.disconnected = True
            for listener in list(self._listeners):
                listener(signal, status, done)
            if not done:
                self._schedule(next_step)
            return GLib.SOURCE_REMOVE

        self._schedule(next_step)

    def _schedule(self, fn: Callable[[], bool]) -> None:
        if self.step_delay > 0:
            self._script_source = GLib.timeout_add(int(self.step_delay * 1000), fn)
        else:
            self._script_source = GLib.idle_add(fn)

    def _default_enroll_script(self) -> list[str]:
        stages = max(self.enroll_stages, 1)
        return ["enroll-stage-passed"] * (stages - 1) + ["enroll-completed"]

    def _default_verify_script(self, finger_id: str) -> list[str]:
        ok = finger_id in self.enrolled or (finger_id == "any" and self.enrolled)
        return ["verify-match" if ok else "verify-no-match"]

    # --------------------------------------------------------------- contract

    def get_device(self, cb: Callback) -> None:
        if not self._enter("get_device", cb):
            return
        if self.no_reader:
            self._fail(cb, ResultKind.NO_READER, ERROR_NO_SUCH_DEVICE)
            return
        self._reply(cb, FAKE_DEVICE)

    def list_enrolled(self, dev, cb: Callback) -> None:
        if self._enter("list_enrolled", cb):
            self._reply(cb, sorted(self.enrolled))

    def claim(self, dev, cb: Callback) -> None:
        if not self._enter("claim", cb):
            return
        if self.claimed:
            self._fail(cb, ResultKind.READER_BUSY, ERROR_ALREADY_IN_USE)
            return
        self.claimed = True
        self._reply(cb, None)

    def release(self, dev, cb: Callback) -> None:
        if not self._enter("release", cb, needs_claim=True):
            return
        self._stop_script()
        self._action = None
        self.claimed = False
        self._reply(cb, None)

    def get_info(self, dev, cb: Callback) -> None:
        if not self._enter("get_info", cb):
            return
        stages = self.enroll_stages if self.claimed and self.enroll_stages > 0 else None
        self._reply(cb, ReaderInfo(self.name, ScanType.from_fprintd(self.scan_type), stages))

    def enroll_start(self, dev, finger_id: str, cb: Callback) -> None:
        if not self._enter("enroll_start", cb, needs_claim=True):
            return
        if self._action is not None:
            self._fail(cb, ResultKind.READER_BUSY, ERROR_ALREADY_IN_USE)
            return
        if finger_id in self.enrolled:
            self._fail(cb, ResultKind.FINGER_ALREADY_ENROLLED, ERROR_FINGER_ALREADY_ENROLLED)
            return
        self._action, self._action_finger = "enroll", finger_id
        self._reply(cb, None)
        self._run_script("enroll", self.enroll_script or self._default_enroll_script())

    def enroll_stop(self, dev, cb: Callback) -> None:
        self._stop_action("enroll_stop", "enroll", cb)

    def verify_start(self, dev, finger_id: str, cb: Callback) -> None:
        if not self._enter("verify_start", cb, needs_claim=True):
            return
        if self._action is not None:
            self._fail(cb, ResultKind.READER_BUSY, ERROR_ALREADY_IN_USE)
            return
        if not self.enrolled:
            self._fail(cb, ResultKind.NO_ENROLLED_PRINTS, ERROR_NO_ENROLLED_PRINTS)
            return
        self._action, self._action_finger = "verify", None
        self._reply(cb, None)
        self._run_script("verify", self.verify_script or self._default_verify_script(finger_id))

    def verify_stop(self, dev, cb: Callback) -> None:
        self._stop_action("verify_stop", "verify", cb)

    def _stop_action(self, method: str, action: str, cb: Callback) -> None:
        if not self._enter(method, cb, needs_claim=True):
            return
        if self._action != action:
            self._fail(cb, ResultKind.UNKNOWN_ERROR, ERROR_NO_ACTION_IN_PROGRESS)
            return
        self._stop_script()
        self._action = None
        self._reply(cb, None)

    def delete_finger(self, dev, finger_id: str, cb: Callback) -> None:
        if not self._enter("delete_finger", cb, needs_claim=True):
            return
        if finger_id not in self.enrolled:
            self._fail(cb, ResultKind.NO_ENROLLED_PRINTS, ERROR_NO_ENROLLED_PRINTS)
            return
        self.enrolled.discard(finger_id)
        self._reply(cb, None)

    def delete_all(self, dev, cb: Callback) -> None:
        if not self._enter("delete_all", cb, needs_claim=True):
            return
        self.enrolled.clear()
        self._reply(cb, None)

    def connect_status(self, dev, on_status: StatusListener) -> Callable[[], None]:
        self._listeners.append(on_status)

        def disconnect() -> None:
            if on_status in self._listeners:
                self._listeners.remove(on_status)

        return disconnect


INTERACTIVE_DELAY = 0.8
"""Seconds between simulated touches when a person is watching."""

_BOTH_INDEXES = {"right-index-finger", "left-index-finger"}

SCENARIOS: dict[str, dict] = {
    "empty": {},
    "enrolled": {"enrolled": _BOTH_INDEXES},
    "swipe": {
        "name": "Fake Swipe Reader",
        "scan_type": "swipe",
        "enroll_stages": 5,
        "enroll_script": [
            "enroll-stage-passed",
            "enroll-swipe-too-short",
            "enroll-stage-passed",
            "enroll-stage-passed",
            "enroll-swipe-too-short",
            "enroll-stage-passed",
            "enroll-completed",
        ],
    },
    "no-reader": {"no_reader": True},
    "no-service": {"service_missing": True},
    "busy": {"errors": {"claim": ResultKind.READER_BUSY}},
    "auth-denied": {
        "enrolled": _BOTH_INDEXES,
        "errors": {
            "enroll_start": ResultKind.AUTH_NOT_GRANTED,
            "delete_finger": ResultKind.AUTH_NOT_GRANTED,
            "delete_all": ResultKind.AUTH_NOT_GRANTED,
        },
    },
    "flaky": {
        "enroll_script": [
            "enroll-stage-passed",
            "enroll-finger-not-centered",
            "enroll-stage-passed",
            "enroll-retry-scan",
            "enroll-stage-passed",
            "enroll-remove-and-retry",
            "enroll-stage-passed",
            "enroll-stage-passed",
            "enroll-too-fast",
            "enroll-stage-passed",
            "enroll-stage-passed",
            "enroll-stage-passed",
            "enroll-completed",
        ],
    },
    "disconnect": {
        "enroll_script": ["enroll-stage-passed"] * 3 + ["enroll-disconnected"],
        "verify_script": ["verify-retry-scan", "verify-disconnected"],
        "enrolled": {"right-index-finger"},
    },
}
