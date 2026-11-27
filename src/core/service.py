# SPDX-License-Identifier: GPL-3.0-or-later
"""ReaderService: all reader logic, independent of the backend (contracts/core-api.md).

Guarantees (constitution, Principle II):
- one operation at a time;
- Stop and Release are called exactly once when an operation ends, whatever the reason
  (except after a disconnection, when fprintd says the device must not be used again);
- callbacks are always called in a later main loop iteration, never synchronously.
"""

import logging
import os
from collections.abc import Callable

from gi.repository import GLib

from .backend import Backend, BackendError, DeviceHandle
from .fingers import Finger
from .messages import message_for
from .models import (
    OperationKind,
    OperationState,
    ProgressEvent,
    ReaderInfo,
    ReaderState,
    ReaderStatus,
)
from .results import ResultKind, ScanType, classify_status

log = logging.getLogger("fingerprints.core")

FAKE_READER_ENV = "FINGERPRINTS_FAKE_READER"

EventCallback = Callable[[ProgressEvent], None]
Step = Callable[[DeviceHandle, Callable], None]


def _later(fn: Callable, *args) -> None:
    def run():
        fn(*args)
        return GLib.SOURCE_REMOVE

    GLib.idle_add(run)


def _fingers_from_ids(ids) -> frozenset[Finger]:
    fingers = set()
    for finger_id in ids:
        try:
            fingers.add(Finger.from_id(finger_id))
        except ValueError:
            log.debug("ignoring unknown finger id from fprintd: %r", finger_id)
    return frozenset(fingers)


class Operation:
    """A running (or finished) reader operation."""

    def __init__(self, kind: OperationKind, on_event: EventCallback):
        if on_event is None:
            raise TypeError("on_event callback is required")
        self.kind = kind
        self.state = OperationState.IDLE
        self._on_event = on_event
        self._scan_type = ScanType.UNKNOWN
        self._total: int | None = None
        self._progress = 0

    def cancel(self) -> None:
        """Cancel the operation. Idempotent; does nothing once it has finished."""

    def _event(self, kind: ResultKind, *, final: bool, raw: str | None = None) -> ProgressEvent:
        return ProgressEvent(
            operation=self.kind,
            kind=kind,
            final=final,
            succeeded=final and kind.succeeded,
            progress=self._progress,
            total=self._total,
            message=message_for(kind, self.kind, self._scan_type),
            raw=raw,
        )

    def _reject(self, kind: ResultKind) -> None:
        """End immediately, without touching the reader."""
        self.state = (
            OperationState.CANCELLED if kind is ResultKind.CANCELLED else (OperationState.FAILED)
        )
        _later(self._on_event, self._event(kind, final=True))


class ScanOperation(Operation):
    """Generic claim → (prepare) → start → events → stop → release runner.

    With ``signal=None`` it is a one-shot action (delete): success is ``success_kind`` as
    soon as ``start`` returns.
    """

    def __init__(
        self,
        service: "ReaderService",
        kind: OperationKind,
        on_event: EventCallback,
        *,
        start: Callable,
        stop: Callable | None = None,
        finger_id: str | None = None,
        signal: str | None = None,
        precheck: Callable[[frozenset[str]], ResultKind | None] | None = None,
        prepare: Callable[[frozenset[str]], list[Step]] | None = None,
        success_kind: ResultKind = ResultKind.DELETED,
    ):
        super().__init__(kind, on_event)
        self._service = service
        self._backend: Backend = service.backend
        self._start_fn = start
        self._stop_fn = stop
        self._finger_id = finger_id
        self._signal = signal
        self._precheck = precheck
        self._prepare = prepare
        self._success_kind = success_kind
        self._dev: DeviceHandle = None
        self._claimed = False
        self._action_started = False
        self._cancel_requested = False
        self._finishing = False
        self._unsubscribe: Callable[[], None] | None = None
        self._timer: int | None = None
        self._steps: list[Step] = []
        self._got_status = False

    # ---------------------------------------------------------------- public

    def cancel(self) -> None:
        if self.state.finished or self._finishing or self._cancel_requested:
            return
        log.debug("%s: cancel requested in state %s", self.kind.value, self.state.value)
        self._cancel_requested = True
        if self.state is OperationState.RUNNING:
            self._finish(ResultKind.CANCELLED)
        # Otherwise a call to fprintd is pending: its callback sees the request.

    # -------------------------------------------------------------- pipeline

    def _run(self) -> None:
        self.state = OperationState.CLAIMING
        self._backend.get_device(self._on_device)

    def _check(self, result) -> bool:
        """Common callback handling. Returns True when the pipeline may continue."""
        if self._finishing:
            return False
        if self._cancel_requested:
            self._finish(ResultKind.CANCELLED)
            return False
        if isinstance(result, BackendError):
            self._finish(result.kind, result.raw)
            return False
        return True

    def _on_device(self, result) -> None:
        if not self._check(result):
            return
        self._dev = result
        if self._precheck or self._prepare:
            self._backend.list_enrolled(self._dev, self._on_enrolled)
        else:
            self._backend.claim(self._dev, self._on_claim)

    def _on_enrolled(self, result) -> None:
        if isinstance(result, BackendError) and result.kind is ResultKind.NO_ENROLLED_PRINTS:
            result = []
        if not self._check(result):
            return
        enrolled = frozenset(result)
        if self._precheck:
            refused = self._precheck(enrolled)
            if refused is not None:
                self._finish(refused)
                return
        if self._prepare:
            self._steps = list(self._prepare(enrolled))
        self._backend.claim(self._dev, self._on_claim)

    def _on_claim(self, result) -> None:
        if not isinstance(result, BackendError):
            self._claimed = True
        if not self._check(result):
            return
        self._backend.get_info(self._dev, self._on_info)

    def _on_info(self, result) -> None:
        if isinstance(result, ReaderInfo):
            self._scan_type = result.scan_type
            self._total = result.enroll_stages
        elif isinstance(result, BackendError):
            log.debug("could not read reader properties: %s", result.raw)
            result = None
        if not self._check(result):
            return
        self.state = OperationState.WAITING_AUTH
        self._next_step(None)

    def _next_step(self, result) -> None:
        if not self._check(result):
            return
        if self._steps:
            step = self._steps.pop(0)
            step(self._dev, self._next_step)
            return
        if self._signal:
            self._unsubscribe = self._backend.connect_status(self._dev, self._on_status)
        self._start_fn(self._dev, self._finger_id, self._on_started)

    def _on_started(self, result) -> None:
        if not isinstance(result, BackendError) and self._signal:
            self._action_started = True
        if not self._check(result):
            return
        if not self._signal:
            self._finish(self._success_kind)
            return
        self.state = OperationState.RUNNING
        self._arm_timer()
        if not self._got_status:
            # Authorization granted and the reader is waiting: now ask for the finger.
            _later(self._on_event, self._event(ResultKind.READY, final=False))

    def _on_status(self, signal: str, status: str, done: bool) -> None:
        if signal != self._signal or self._finishing or self.state.finished:
            return
        self._action_started = True
        self._got_status = True
        self._arm_timer()
        kind = classify_status(status)
        log.debug("%s status: %s (done=%s) -> %s", signal, status, done, kind.value)
        if kind.advances:
            self._progress += 1
            if kind is ResultKind.ENROLL_COMPLETED and self._total:
                self._progress = self._total
            if self._total:
                self._progress = min(self._progress, self._total)
        if kind.final or done:
            if not kind.final:
                kind = ResultKind.UNKNOWN_ERROR
            self._finish(kind, status)
            return
        _later(self._on_event, self._event(kind, final=False, raw=status))

    # ---------------------------------------------------------------- timer

    def _arm_timer(self) -> None:
        self._disarm_timer()
        timeout = self._service.inactivity_timeout
        if timeout and timeout > 0:
            self._timer = GLib.timeout_add(int(timeout * 1000), self._on_timeout)

    def _disarm_timer(self) -> None:
        if self._timer is not None:
            GLib.source_remove(self._timer)
            self._timer = None

    def _on_timeout(self) -> bool:
        self._timer = None
        if not self._finishing:
            log.debug("%s: inactivity timeout", self.kind.value)
            self._finish(ResultKind.TIMEOUT)
        return GLib.SOURCE_REMOVE

    # --------------------------------------------------------------- finish

    def _finish(self, kind: ResultKind, raw: str | None = None) -> None:
        if self._finishing:
            return
        self._finishing = True
        self._disarm_timer()
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
        log.debug("%s: finishing with %s [%s]", self.kind.value, kind.value, raw)

        if kind is ResultKind.DISCONNECTED:
            # fprintd: "no other actions should be taken" on a disconnected device.
            self._complete(kind, raw)
            return

        def after_release(result=None) -> None:
            if isinstance(result, BackendError):
                log.debug("release failed: %s", result.raw)
            self._complete(kind, raw)

        def release(result=None) -> None:
            if isinstance(result, BackendError):
                log.debug("stop failed: %s", result.raw)
            if self._claimed:
                self._claimed = False
                self._backend.release(self._dev, after_release)
            else:
                after_release()

        if self._action_started and self._stop_fn:
            self._action_started = False
            self._stop_fn(self._dev, release)
        else:
            release()

    def _complete(self, kind: ResultKind, raw: str | None) -> None:
        if kind is ResultKind.CANCELLED:
            self.state = OperationState.CANCELLED
        elif kind.succeeded:
            self.state = OperationState.SUCCEEDED
        else:
            self.state = OperationState.FAILED
        self._service._operation_finished(self)
        _later(self._on_event, self._event(kind, final=True, raw=raw))


class _StatusProbe:
    """Short claim/release cycle that reads reader info and enrolled fingers."""

    def __init__(self, service: "ReaderService", on_done: Callable[[ReaderStatus], None]):
        self._service = service
        self._backend = service.backend
        self._on_done = on_done
        self._dev = None
        self._enrolled: frozenset[Finger] = frozenset()
        self._info: ReaderInfo | None = None
        self._cancelled = False
        self._done = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        self._backend.get_device(self._on_device)

    def _on_device(self, result) -> None:
        if self._cancelled:
            return self._finish(self._error_status(ResultKind.CANCELLED))
        if isinstance(result, BackendError):
            return self._finish(self._error_status(result.kind))
        self._dev = result
        self._backend.list_enrolled(self._dev, self._on_enrolled)

    def _on_enrolled(self, result) -> None:
        if isinstance(result, BackendError):
            if result.kind is not ResultKind.NO_ENROLLED_PRINTS:
                return self._finish(self._error_status(result.kind))
            result = []
        self._enrolled = _fingers_from_ids(result)
        if self._cancelled:
            return self._finish(self._error_status(ResultKind.CANCELLED))
        self._backend.claim(self._dev, self._on_claim)

    def _on_claim(self, result) -> None:
        claimed = not isinstance(result, BackendError)
        if not claimed:
            # Busy reader (e.g. GNOME Settings): still report what we know, without stages.
            log.debug("status: claim failed (%s); reporting without enroll stages", result.raw)

        def on_info(info) -> None:
            if isinstance(info, ReaderInfo):
                self._info = info
            if claimed:
                self._backend.release(self._dev, lambda _r: self._finish(self._available()))
            else:
                self._finish(self._available())

        self._backend.get_info(self._dev, on_info)

    def _available(self) -> ReaderStatus:
        if self._cancelled:
            return self._error_status(ResultKind.CANCELLED)
        info = self._info or ReaderInfo("", ScanType.UNKNOWN, None)
        return ReaderStatus(ReaderState.AVAILABLE, info, self._enrolled)

    @staticmethod
    def _error_status(kind: ResultKind) -> ReaderStatus:
        state = {
            ResultKind.NO_READER: ReaderState.NO_READER,
            ResultKind.SERVICE_MISSING: ReaderState.SERVICE_MISSING,
        }.get(kind, ReaderState.ERROR)
        return ReaderStatus(state, result=kind, message=message_for(kind))

    def _finish(self, status: ReaderStatus) -> None:
        if self._done:
            return
        self._done = True
        self._service._status_finished(self, status)
        _later(self._on_done, status)


class ReaderService:
    """Entry point of the core. Create it with :func:`create_service`."""

    def __init__(self, backend: Backend, inactivity_timeout: float = 60.0):
        self.backend = backend
        self.inactivity_timeout = inactivity_timeout
        self._active = None
        self._closed = False
        self._last_status: ReaderStatus | None = None

    @property
    def busy(self) -> bool:
        return self._active is not None

    # ---------------------------------------------------------------- status

    def get_status(self, on_done: Callable[[ReaderStatus], None]) -> None:
        if on_done is None:
            raise TypeError("on_done callback is required")
        if self._closed or self._active is not None:
            kind = ResultKind.CANCELLED if self._closed else ResultKind.OPERATION_IN_PROGRESS
            status = self._last_status or ReaderStatus(
                ReaderState.ERROR, result=kind, message=message_for(kind)
            )
            _later(on_done, status)
            return
        probe = _StatusProbe(self, on_done)
        self._active = probe
        probe.run()

    def _status_finished(self, probe: _StatusProbe, status: ReaderStatus) -> None:
        if self._active is probe:
            self._active = None
        if status.state is ReaderState.AVAILABLE:
            self._last_status = status

    # ------------------------------------------------------------ operations

    def enroll(self, finger: Finger, on_event: EventCallback, *, replace: bool = False):
        finger_id = Finger(finger).id
        b = self.backend

        def precheck(enrolled):
            if finger_id in enrolled and not replace:
                return ResultKind.FINGER_ALREADY_ENROLLED
            return None

        def prepare(enrolled):
            if finger_id in enrolled:
                return [lambda dev, cb: b.delete_finger(dev, finger_id, cb)]
            return []

        op = ScanOperation(
            self,
            OperationKind.ENROLL,
            on_event,
            start=b.enroll_start,
            stop=b.enroll_stop,
            finger_id=finger_id,
            signal="enroll",
            precheck=precheck,
            prepare=prepare,
        )
        return self._submit(op)

    def verify(self, finger: Finger | None, on_event: EventCallback):
        finger_id = Finger(finger).id if finger is not None else "any"
        b = self.backend

        def precheck(enrolled):
            if not enrolled:
                return ResultKind.NO_ENROLLED_PRINTS
            if finger_id != "any" and finger_id not in enrolled:
                return ResultKind.FINGER_NOT_ENROLLED
            return None

        op = ScanOperation(
            self,
            OperationKind.VERIFY,
            on_event,
            start=b.verify_start,
            stop=b.verify_stop,
            finger_id=finger_id,
            signal="verify",
            precheck=precheck,
        )
        return self._submit(op)

    def delete(self, finger: Finger, on_event: EventCallback):
        finger_id = Finger(finger).id

        def precheck(enrolled):
            return None if finger_id in enrolled else ResultKind.FINGER_NOT_ENROLLED

        op = ScanOperation(
            self,
            OperationKind.DELETE,
            on_event,
            start=self.backend.delete_finger,
            finger_id=finger_id,
            precheck=precheck,
            success_kind=ResultKind.DELETED,
        )
        return self._submit(op)

    def delete_all(self, on_event: EventCallback):
        b = self.backend
        op = ScanOperation(
            self,
            OperationKind.DELETE_ALL,
            on_event,
            start=lambda dev, _finger, cb: b.delete_all(dev, cb),
            success_kind=ResultKind.DELETED,
        )
        return self._submit(op)

    def close(self) -> None:
        """Cancel the active operation (releasing the reader) and refuse new ones."""
        self._closed = True
        if self._active is not None:
            self._active.cancel()

    # -------------------------------------------------------------- internals

    def _submit(self, op: ScanOperation) -> ScanOperation:
        if self._closed:
            op._reject(ResultKind.CANCELLED)
        elif self._active is not None:
            op._reject(ResultKind.OPERATION_IN_PROGRESS)
        else:
            self._active = op
            op._run()
        return op

    def _operation_finished(self, op) -> None:
        if self._active is op:
            self._active = None


def create_service(
    *, backend: Backend | None = None, inactivity_timeout: float = 60.0
) -> ReaderService:
    """Create the reader service.

    Without ``backend``: the simulated reader when ``FINGERPRINTS_FAKE_READER`` names a
    scenario, otherwise the real fprintd backend (which connects lazily).
    """
    if backend is None:
        scenario = os.environ.get(FAKE_READER_ENV)
        if scenario:
            from .fake import FakeBackend

            backend = FakeBackend.from_scenario(scenario, interactive=True)
        else:
            from .fprint import FprintBackend

            backend = FprintBackend()
    return ReaderService(backend, inactivity_timeout)
