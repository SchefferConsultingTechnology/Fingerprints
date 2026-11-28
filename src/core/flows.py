# SPDX-License-Identifier: GPL-3.0-or-later
"""Screen flows for enrolling and testing, independent of any UI toolkit.

A flow turns the core's ProgressEvents into immutable FlowViews that a screen only has to
draw: phase, progress, guiding instruction, tone and the actions to offer
(specs/002-gnome-mvp-ui/data-model.md and contracts/core-flows.md).
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum

from gi.repository import GLib

from .fingers import Finger
from .i18n import N_, _
from .models import OperationKind, ProgressEvent
from .results import ResultKind as R
from .service import Operation, ReaderService


class FlowPhase(Enum):
    PREPARING = "preparing"
    READY = "ready"
    SCANNING = "scanning"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def final(self) -> bool:
        return self in (FlowPhase.SUCCEEDED, FlowPhase.FAILED, FlowPhase.CANCELLED)


class Tone(Enum):
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    WARNING = "warning"
    ERROR = "error"


class FlowAction(Enum):
    CANCEL = "cancel"
    RETRY = "retry"
    TEST_NOW = "test-now"
    CHOOSE_ANOTHER = "choose-another"
    BACK = "back"
    DONE = "done"


@dataclass(frozen=True)
class FlowView:
    operation: OperationKind
    finger: Finger | None
    phase: FlowPhase
    progress: int = 0
    total: int | None = None
    instruction: str = ""
    tone: Tone = Tone.NEUTRAL
    pulse: bool = False
    actions: tuple[FlowAction, ...] = (FlowAction.CANCEL,)
    result: R | None = None

    @property
    def fraction(self) -> float:
        if not self.total:
            return 0.0
        return max(0.0, min(1.0, self.progress / self.total))


_RETRY_BACK = (FlowAction.RETRY, FlowAction.BACK)
_FAILURE_ACTIONS = {
    R.AUTH_NOT_GRANTED: _RETRY_BACK,
    R.READER_BUSY: _RETRY_BACK,
    R.TIMEOUT: _RETRY_BACK,
    R.ENROLL_FAILED: _RETRY_BACK,
    R.UNKNOWN_ERROR: _RETRY_BACK,
    R.NO_MATCH: _RETRY_BACK,
    R.DUPLICATE: (FlowAction.RETRY, FlowAction.CHOOSE_ANOTHER),
}

PREPARING_ENROLL = N_("The system may ask for your password.")
PREPARING_VERIFY = N_("Preparing the reader…")


def view_for_event(event: ProgressEvent, previous: FlowView) -> FlowView:
    """Pure transition from the previous view and a core event to the next view."""
    common = {
        "progress": event.progress,
        "total": event.total if event.total is not None else previous.total,
        "instruction": event.message,
        "result": event.kind,
        "pulse": False,
    }
    kind = event.kind
    if kind is R.READY:
        return replace(
            previous,
            phase=FlowPhase.READY,
            tone=Tone.NEUTRAL,
            actions=(FlowAction.CANCEL,),
            **common,
        )
    if not event.final:
        return replace(
            previous,
            phase=FlowPhase.SCANNING,
            tone=Tone.POSITIVE if kind.advances else Tone.WARNING,
            actions=(FlowAction.CANCEL,),
            **{**common, "pulse": kind.advances},
        )
    if kind is R.CANCELLED:
        return replace(previous, phase=FlowPhase.CANCELLED, tone=Tone.NEUTRAL, actions=(), **common)
    if event.succeeded:
        actions = (
            (FlowAction.TEST_NOW, FlowAction.DONE)
            if previous.operation is OperationKind.ENROLL
            else (FlowAction.DONE, FlowAction.RETRY)
        )
        return replace(
            previous,
            phase=FlowPhase.SUCCEEDED,
            tone=Tone.POSITIVE,
            actions=actions,
            **{**common, "pulse": kind.advances},
        )
    return replace(
        previous,
        phase=FlowPhase.FAILED,
        tone=Tone.WARNING if kind is R.NO_MATCH else Tone.ERROR,
        actions=_FAILURE_ACTIONS.get(kind, (FlowAction.BACK,)),
        **common,
    )


class _Flow:
    operation_kind: OperationKind
    preparing_text: str

    def __init__(
        self,
        service: ReaderService,
        finger: Finger | None,
        on_view: Callable[[FlowView], None],
    ):
        self._service = service
        self._finger = finger
        self._on_view = on_view
        self._operation: Operation | None = None
        self._view = FlowView(self.operation_kind, finger, FlowPhase.PREPARING)

    @property
    def view(self) -> FlowView:
        return self._view

    @property
    def finger(self) -> Finger | None:
        return self._finger

    def start(self) -> None:
        """Start (or restart after a final view) the flow."""
        if self._operation is not None and not self._view.phase.final:
            return
        self._view = FlowView(
            self.operation_kind,
            self._finger,
            FlowPhase.PREPARING,
            instruction=_(self.preparing_text),
        )
        preparing = self._view

        def emit_preparing():
            self._on_view(preparing)
            return GLib.SOURCE_REMOVE

        GLib.idle_add(emit_preparing)
        self._operation = self._begin(self._on_event)

    def cancel(self) -> None:
        if self._operation is not None and not self._view.phase.final:
            self._operation.cancel()

    def _on_event(self, event: ProgressEvent) -> None:
        self._view = view_for_event(event, self._view)
        self._on_view(self._view)

    def _begin(self, on_event) -> Operation:
        raise NotImplementedError


class EnrollFlow(_Flow):
    operation_kind = OperationKind.ENROLL
    preparing_text = PREPARING_ENROLL

    def __init__(self, service, finger: Finger, on_view, *, replace: bool = False):
        super().__init__(service, finger, on_view)
        self._replace = replace

    def _begin(self, on_event) -> Operation:
        return self._service.enroll(self._finger, on_event, replace=self._replace)


class VerifyFlow(_Flow):
    operation_kind = OperationKind.VERIFY
    preparing_text = PREPARING_VERIFY

    def _begin(self, on_event) -> Operation:
        return self._service.verify(self._finger, on_event)
