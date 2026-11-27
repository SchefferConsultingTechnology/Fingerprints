# SPDX-License-Identifier: GPL-3.0-or-later
"""US3: enrollment with visible progress and guiding messages."""

from conftest import run_until
from fingerprints.core.fingers import Finger
from fingerprints.core.models import OperationState
from fingerprints.core.results import ResultKind as R
from service.helpers import Recorder, make_service

THUMB = Finger.LEFT_THUMB


def enroll(service, finger=THUMB, **kwargs):
    rec = Recorder()
    op = service.enroll(finger, rec, **kwargs)
    return rec, op


def test_nine_good_touches_count_one_to_nine():
    service, fake = make_service()
    rec, op = enroll(service)
    final = rec.wait()
    assert [e.progress for e in rec.touches] == list(range(1, 10))
    assert all(e.total == 9 for e in rec.events)
    assert [e.final for e in rec.touches] == [False] * 8 + [True]
    assert final.kind is R.ENROLL_COMPLETED and final.succeeded
    assert final.message == "Done! Your fingerprint has been enrolled."
    assert op.state is OperationState.SUCCEEDED
    assert "left-thumb" in fake.enrolled
    assert fake.calls[-2:] == ["enroll_stop", "release"]


def test_off_center_touch_does_not_advance():
    service, _ = make_service(
        enroll_stages=3,
        enroll_script=[
            "enroll-stage-passed",
            "enroll-finger-not-centered",
            "enroll-stage-passed",
            "enroll-completed",
        ],
    )
    rec, _ = enroll(service)
    rec.wait()
    off = rec.touches[1]
    assert off.kind is R.NOT_CENTERED and off.progress == 1 and not off.final
    assert off.message == "Center your finger on the reader."
    assert [e.progress for e in rec.touches] == [1, 1, 2, 3]


def test_authorization_not_granted_writes_nothing_and_releases():
    service, fake = make_service(errors={"enroll_start": R.AUTH_NOT_GRANTED})
    rec, op = enroll(service)
    final = rec.wait()
    assert final.kind is R.AUTH_NOT_GRANTED and not final.succeeded
    assert "password" in final.message
    assert op.state is OperationState.FAILED
    assert fake.enrolled == set()
    assert fake.calls[-1] == "release" and "enroll_stop" not in fake.calls


def test_giving_up_in_the_middle():
    service, fake = make_service(step_delay=0.02)
    rec, op = enroll(service)
    run_until(lambda: len(rec.events) >= 3)
    op.cancel()
    final = rec.wait()
    assert final.kind is R.CANCELLED
    assert fake.enrolled == set()
    assert fake.calls.count("enroll_stop") == 1
    assert fake.calls.count("release") == 1
    assert not fake.claimed


def test_already_enrolled_without_replace_is_refused_before_claiming():
    service, fake = make_service(enrolled={"left-thumb"})
    rec, _ = enroll(service)
    assert rec.wait().kind is R.FINGER_ALREADY_ENROLLED
    assert "claim" not in fake.calls


def test_replace_deletes_then_enrolls():
    service, fake = make_service(enrolled={"left-thumb"})
    rec, _ = enroll(service, replace=True)
    assert rec.wait().kind is R.ENROLL_COMPLETED
    assert fake.calls.index("delete_finger") < fake.calls.index("enroll_start")
    assert "left-thumb" in fake.enrolled


def test_replace_of_a_new_finger_does_not_delete():
    service, fake = make_service()
    rec, _ = enroll(service, replace=True)
    rec.wait()
    assert "delete_finger" not in fake.calls


def test_terminal_reader_answers():
    for status, kind in [
        ("enroll-data-full", R.DATA_FULL),
        ("enroll-duplicate", R.DUPLICATE),
        ("enroll-failed", R.ENROLL_FAILED),
        ("enroll-unknown-error", R.UNKNOWN_ERROR),
    ]:
        service, fake = make_service(enroll_script=["enroll-stage-passed", status])
        rec, _ = enroll(service)
        final = rec.wait()
        assert final.kind is kind
        assert final.raw == status
        assert fake.calls[-2:] == ["enroll_stop", "release"]


def test_unknown_status_keeps_raw_code_out_of_the_message():
    service, _ = make_service(enroll_script=["enroll-brand-new-status"])
    rec, _ = enroll(service)
    final = rec.wait()
    assert final.kind is R.UNKNOWN_ERROR
    assert final.raw == "enroll-brand-new-status"
    assert "enroll-" not in final.message


def test_disconnection_does_not_touch_the_device_again():
    service, fake = make_service(enroll_script=["enroll-stage-passed", "enroll-disconnected"])
    rec, _ = enroll(service)
    assert rec.wait().kind is R.DISCONNECTED
    assert "enroll_stop" not in fake.calls and "release" not in fake.calls


def test_busy_reader():
    service, _ = make_service(errors={"claim": R.READER_BUSY})
    rec, _ = enroll(service)
    assert rec.wait().kind is R.READER_BUSY


def test_unknown_total_reports_progress_without_total():
    service, _ = make_service(
        enroll_stages=0,
        enroll_script=["enroll-stage-passed", "enroll-stage-passed", "enroll-completed"],
    )
    rec, _ = enroll(service)
    rec.wait()
    assert [e.progress for e in rec.touches] == [1, 2, 3]
    assert all(e.total is None for e in rec.events)


def test_early_completion_fills_the_progress():
    service, _ = make_service(
        enroll_stages=9, enroll_script=["enroll-stage-passed"] * 5 + ["enroll-completed"]
    )
    rec, _ = enroll(service)
    final = rec.wait()
    assert final.progress == final.total == 9


def test_progress_never_exceeds_total():
    service, _ = make_service(
        enroll_stages=2, enroll_script=["enroll-stage-passed"] * 4 + ["enroll-completed"]
    )
    rec, _ = enroll(service)
    rec.wait()
    assert max(e.progress for e in rec.events) == 2


def test_ready_prompt_comes_first_after_authorization():
    service, _ = make_service()
    rec, _ = enroll(service)
    rec.wait()
    ready = rec.events[0]
    assert ready.kind is R.READY and not ready.final and ready.progress == 0
    assert ready.total == 9
    assert ready.message == "Touch the reader with the finger you chose."
    assert [e.kind for e in rec.events].count(R.READY) == 1


def test_no_ready_prompt_when_refused_or_not_authorized():
    service, _ = make_service(errors={"enroll_start": R.AUTH_NOT_GRANTED})
    rec, _ = enroll(service)
    rec.wait()
    assert R.READY not in rec.kinds

    service, _ = make_service(enrolled={"left-thumb"})
    rec, _ = enroll(service)
    rec.wait()
    assert R.READY not in rec.kinds
