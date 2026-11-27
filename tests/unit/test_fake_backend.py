# SPDX-License-Identifier: GPL-3.0-or-later
"""US2: the simulated reader keeps a coherent state, like fprintd."""

from conftest import run_until
from fingerprints.core.backend import BackendError
from fingerprints.core.fake import FAKE_DEVICE, FakeBackend
from fingerprints.core.results import ResultKind

DEV = FAKE_DEVICE


def call(method, *args):
    box = []
    method(*args, box.append)
    run_until(lambda: box)
    return box[0]


def run_enroll(fake, finger="left-thumb"):
    statuses = []
    fake.connect_status(DEV, lambda *s: statuses.append(s))
    assert call(fake.enroll_start, DEV, finger) is None
    run_until(lambda: statuses and statuses[-1][2])
    return statuses


def test_completed_enrollment_adds_the_finger():
    fake = FakeBackend(enroll_stages=3)
    call(fake.claim, DEV)
    statuses = run_enroll(fake)
    assert [s[1] for s in statuses] == [
        "enroll-stage-passed",
        "enroll-stage-passed",
        "enroll-completed",
    ]
    assert "left-thumb" in fake.enrolled


def test_delete_removes_and_delete_all_clears():
    fake = FakeBackend(enrolled={"left-thumb", "right-thumb"})
    call(fake.claim, DEV)
    call(fake.delete_finger, DEV, "left-thumb")
    assert fake.enrolled == {"right-thumb"}
    call(fake.delete_all, DEV)
    assert fake.enrolled == set()


def test_double_claim_is_busy():
    fake = FakeBackend()
    call(fake.claim, DEV)
    result = call(fake.claim, DEV)
    assert isinstance(result, BackendError) and result.kind is ResultKind.READER_BUSY


def test_action_without_claim_fails_like_fprintd():
    fake = FakeBackend()
    result = call(fake.enroll_start, DEV, "left-thumb")
    assert result.kind is ResultKind.UNKNOWN_ERROR
    assert result.raw.endswith("ClaimDevice")


def test_calls_are_recorded_in_order():
    fake = FakeBackend()
    call(fake.get_device)
    call(fake.claim, DEV)
    call(fake.release, DEV)
    assert fake.calls == ["get_device", "claim", "release"]


def test_after_disconnection_everything_fails():
    fake = FakeBackend(enroll_script=["enroll-stage-passed", "enroll-disconnected"])
    call(fake.claim, DEV)
    run_enroll(fake)
    assert fake.disconnected
    assert call(fake.release, DEV).kind is ResultKind.DISCONNECTED
    assert call(fake.get_device).kind is ResultKind.DISCONNECTED


def test_injected_error_per_method():
    fake = FakeBackend(errors={"enroll_start": ResultKind.AUTH_NOT_GRANTED})
    call(fake.claim, DEV)
    result = call(fake.enroll_start, DEV, "left-thumb")
    assert result.kind is ResultKind.AUTH_NOT_GRANTED
    assert result.raw == "net.reactivated.Fprint.Error.PermissionDenied"
