# SPDX-License-Identifier: GPL-3.0-or-later
"""Operation runner guarantees (SC-003): one at a time, cancel, timeout, release."""

from conftest import drain, run_until
from fingerprints.core.models import OperationKind, OperationState
from fingerprints.core.results import ResultKind
from fingerprints.core.service import ScanOperation
from service.helpers import Recorder, make_service


def verify_op(service, fake, recorder, **kwargs):
    op = ScanOperation(
        service,
        OperationKind.VERIFY,
        recorder,
        start=fake.verify_start,
        stop=fake.verify_stop,
        finger_id="any",
        signal="verify",
        **kwargs,
    )
    return service._submit(op)


def slow_service(**kwargs):
    # Long script so the operation stays RUNNING until we act on it.
    return make_service(
        enrolled={"right-index-finger"},
        verify_script=["verify-retry-scan"] * 50 + ["verify-match"],
        step_delay=0.05,
        **kwargs,
    )


def test_successful_operation_stops_and_releases_once():
    service, fake = make_service(enrolled={"right-index-finger"})
    rec = Recorder()
    op = verify_op(service, fake, rec)
    final = rec.wait()
    assert final.kind is ResultKind.MATCH and final.succeeded
    assert op.state is OperationState.SUCCEEDED
    assert fake.calls.count("verify_stop") == 1
    assert fake.calls.count("release") == 1
    assert not fake.claimed and not service.busy


def test_second_operation_is_refused_without_touching_the_reader():
    service, fake = slow_service()
    first = Recorder()
    verify_op(service, fake, first)
    run_until(lambda: "verify_start" in fake.calls)
    calls_before = list(fake.calls)

    second = Recorder()
    op2 = verify_op(service, fake, second)
    assert second.wait().kind is ResultKind.OPERATION_IN_PROGRESS
    assert op2.state is OperationState.FAILED
    assert fake.calls[: len(calls_before)] == calls_before
    assert "get_device" not in fake.calls[len(calls_before) :]


def test_cancel_while_claiming():
    service, fake = slow_service()
    rec = Recorder()
    op = verify_op(service, fake, rec)
    op.cancel()  # get_device is still pending
    assert rec.wait().kind is ResultKind.CANCELLED
    assert op.state is OperationState.CANCELLED
    assert "verify_start" not in fake.calls
    assert not fake.claimed


def test_cancel_while_waiting_for_authorization_ignores_the_late_answer():
    service, fake = slow_service()
    rec = Recorder()
    op = verify_op(service, fake, rec)
    run_until(lambda: "verify_start" in fake.calls)
    assert op.state is OperationState.WAITING_AUTH
    op.cancel()
    assert rec.wait().kind is ResultKind.CANCELLED
    assert fake.calls.count("verify_stop") == 1
    assert fake.calls.count("release") == 1
    assert not fake.claimed


def test_cancel_while_running_and_cancel_is_idempotent():
    service, fake = slow_service()
    rec = Recorder()
    op = verify_op(service, fake, rec)
    run_until(lambda: op.state is OperationState.RUNNING)
    op.cancel()
    op.cancel()
    assert rec.wait().kind is ResultKind.CANCELLED
    op.cancel()
    drain(0.1)
    assert len(rec.finals) == 1
    assert fake.calls.count("verify_stop") == 1
    assert fake.calls.count("release") == 1


def test_inactivity_timeout_releases_the_reader():
    service, fake = make_service(
        inactivity_timeout=0.05,
        enrolled={"right-index-finger"},
        verify_script=["verify-match"],
        step_delay=1.0,  # the reader never answers in time
    )
    rec = Recorder()
    verify_op(service, fake, rec)
    assert rec.wait().kind is ResultKind.TIMEOUT
    assert fake.calls.count("verify_stop") == 1
    assert fake.calls.count("release") == 1


def test_zero_timeout_never_expires():
    service, fake = make_service(
        inactivity_timeout=0,
        enrolled={"right-index-finger"},
        verify_script=["verify-match"],
        step_delay=0.2,
    )
    rec = Recorder()
    verify_op(service, fake, rec)
    assert rec.wait().kind is ResultKind.MATCH


def test_claim_error_ends_without_release():
    service, fake = make_service(
        enrolled={"right-index-finger"}, errors={"claim": ResultKind.READER_BUSY}
    )
    rec = Recorder()
    verify_op(service, fake, rec)
    assert rec.wait().kind is ResultKind.READER_BUSY
    assert "release" not in fake.calls


def test_disconnection_ends_without_stop_or_release():
    service, fake = make_service(
        enrolled={"right-index-finger"},
        verify_script=["verify-retry-scan", "verify-disconnected"],
    )
    rec = Recorder()
    verify_op(service, fake, rec)
    assert rec.wait().kind is ResultKind.DISCONNECTED
    assert "verify_stop" not in fake.calls
    assert "release" not in fake.calls
    assert not service.busy


def test_close_cancels_active_and_refuses_new_operations():
    service, fake = slow_service()
    rec = Recorder()
    op = verify_op(service, fake, rec)
    run_until(lambda: op.state is OperationState.RUNNING)
    service.close()
    service.close()
    assert rec.wait().kind is ResultKind.CANCELLED
    assert fake.calls.count("release") == 1

    later = Recorder()
    verify_op(service, fake, later)
    assert later.wait().kind is ResultKind.CANCELLED


def test_callbacks_are_never_synchronous():
    service, fake = make_service(errors={"get_device": ResultKind.NO_READER})
    rec = Recorder()
    verify_op(service, fake, rec)
    assert rec.events == []
    rec.wait()

    rec2 = Recorder()
    service2, fake2 = slow_service()
    verify_op(service2, fake2, Recorder())
    verify_op(service2, fake2, rec2)  # refused
    assert rec2.events == []
    rec2.wait()
