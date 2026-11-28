# SPDX-License-Identifier: GPL-3.0-or-later
"""Screen flows (contracts/core-flows.md, data-model.md): FlowView transitions."""

import pytest

from conftest import run_until
from fingerprints.core.fake import FakeBackend
from fingerprints.core.fingers import Finger
from fingerprints.core.flows import (
    EnrollFlow,
    FlowAction,
    FlowPhase,
    FlowView,
    Tone,
    VerifyFlow,
    view_for_event,
)
from fingerprints.core.models import OperationKind, ProgressEvent
from fingerprints.core.results import ResultKind as R
from fingerprints.core.service import ReaderService

A = FlowAction
THUMB = Finger.LEFT_THUMB


class Views:
    def __init__(self):
        self.items: list[FlowView] = []

    def __call__(self, view):
        self.items.append(view)

    @property
    def phases(self):
        return [v.phase for v in self.items]

    def wait_final(self):
        final = (FlowPhase.SUCCEEDED, FlowPhase.FAILED, FlowPhase.CANCELLED)
        run_until(lambda: self.items and self.items[-1].phase in final)
        return self.items[-1]


def service(**kwargs):
    return ReaderService(FakeBackend(**kwargs), inactivity_timeout=0)


def enroll(svc, finger=THUMB, **kwargs):
    views = Views()
    flow = EnrollFlow(svc, finger, views, **kwargs)
    flow.start()
    return flow, views


def test_enroll_happy_path():
    flow, views = enroll(service(enroll_stages=3))
    assert views.items == []  # PREPARING arrives asynchronously
    final = views.wait_final()
    assert views.phases[:2] == [FlowPhase.PREPARING, FlowPhase.READY]
    assert views.items[0].actions == (A.CANCEL,)
    ready = views.items[1]
    assert ready.fraction == 0 and ready.total == 3 and ready.instruction
    scanning = [v for v in views.items if v.phase is FlowPhase.SCANNING]
    assert [v.progress for v in scanning] == [1, 2]
    assert all(v.pulse and v.tone is Tone.POSITIVE for v in scanning)
    assert final.phase is FlowPhase.SUCCEEDED
    assert final.actions == (A.TEST_NOW, A.DONE)
    assert final.fraction == 1.0 and final.pulse
    assert final.result is R.ENROLL_COMPLETED
    assert flow.view is final


def test_warning_touch_does_not_pulse():
    _, views = enroll(
        service(
            enroll_stages=2,
            enroll_script=["enroll-finger-not-centered", "enroll-stage-passed", "enroll-completed"],
        )
    )
    views.wait_final()
    warning = views.items[2]
    assert warning.phase is FlowPhase.SCANNING
    assert warning.tone is Tone.WARNING and not warning.pulse and warning.progress == 0
    assert warning.instruction == "Center your finger on the reader."


def test_cancel():
    flow, views = enroll(service(step_delay=0.02))
    run_until(lambda: FlowPhase.SCANNING in views.phases)
    flow.cancel()
    flow.cancel()
    final = views.wait_final()
    assert final.phase is FlowPhase.CANCELLED and final.actions == ()


@pytest.mark.parametrize(
    ("errors", "script", "result", "actions"),
    [
        ({"enroll_start": R.AUTH_NOT_GRANTED}, None, R.AUTH_NOT_GRANTED, (A.RETRY, A.BACK)),
        ({"claim": R.READER_BUSY}, None, R.READER_BUSY, (A.RETRY, A.BACK)),
        ({}, ["enroll-duplicate"], R.DUPLICATE, (A.RETRY, A.CHOOSE_ANOTHER)),
        ({}, ["enroll-data-full"], R.DATA_FULL, (A.BACK,)),
        ({}, ["enroll-stage-passed", "enroll-disconnected"], R.DISCONNECTED, (A.BACK,)),
        ({}, ["enroll-failed"], R.ENROLL_FAILED, (A.RETRY, A.BACK)),
    ],
)
def test_failure_actions(errors, script, result, actions):
    _, views = enroll(service(errors=errors, enroll_script=script))
    final = views.wait_final()
    assert final.phase is FlowPhase.FAILED
    assert final.result is result
    assert final.tone is Tone.ERROR
    assert final.actions == actions
    assert final.instruction


def test_replace_is_passed_to_the_core():
    svc = service(enrolled={"left-thumb"})
    _, views = enroll(svc, replace=True)
    assert views.wait_final().phase is FlowPhase.SUCCEEDED
    assert "delete_finger" in svc.backend.calls


def test_start_again_after_final_restarts():
    svc = service(errors={"enroll_start": R.AUTH_NOT_GRANTED})
    flow, views = enroll(svc)
    views.wait_final()
    svc.backend.errors.clear()
    count = len(views.items)
    flow.start()
    run_until(lambda: len(views.items) > count and views.items[-1].phase is FlowPhase.SUCCEEDED)
    assert views.items[count].phase is FlowPhase.PREPARING


def test_verify_match():
    views = Views()
    VerifyFlow(service(enrolled={"left-thumb"}), THUMB, views).start()
    final = views.wait_final()
    assert FlowPhase.READY in views.phases
    assert final.phase is FlowPhase.SUCCEEDED and final.actions == (A.DONE, A.RETRY)


def test_verify_no_match_is_a_warning():
    views = Views()
    svc = service(enrolled={"left-thumb"}, verify_script=["verify-retry-scan", "verify-no-match"])
    VerifyFlow(svc, None, views).start()
    final = views.wait_final()
    assert final.phase is FlowPhase.FAILED
    assert final.tone is Tone.WARNING
    assert final.actions == (A.RETRY, A.BACK)
    assert any(v.phase is FlowPhase.SCANNING and v.tone is Tone.WARNING for v in views.items)


def test_view_for_event_is_pure():
    previous = FlowView(OperationKind.ENROLL, THUMB, FlowPhase.READY, total=9)
    event = ProgressEvent(OperationKind.ENROLL, R.STAGE_PASSED, False, False, 1, 9, "ok", "raw")
    assert view_for_event(event, previous) == view_for_event(event, previous)
    assert view_for_event(event, previous).progress == 1
