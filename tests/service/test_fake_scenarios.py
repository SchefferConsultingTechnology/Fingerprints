# SPDX-License-Identifier: GPL-3.0-or-later
"""US2: named scenarios and choosing the simulated reader without code changes."""

import pytest

from fingerprints.core.fake import SCENARIOS, FakeBackend
from fingerprints.core.fingers import Finger
from fingerprints.core.fprint import FprintBackend
from fingerprints.core.models import ReaderState
from fingerprints.core.results import ResultKind, ScanType
from fingerprints.core.service import FAKE_READER_ENV, ReaderService, create_service
from service.helpers import Recorder, wait_status


def service_for(name):
    return ReaderService(FakeBackend.from_scenario(name), inactivity_timeout=0)


def test_all_documented_scenarios_exist():
    assert set(SCENARIOS) == {
        "empty",
        "enrolled",
        "swipe",
        "no-reader",
        "no-service",
        "busy",
        "auth-denied",
        "flaky",
        "disconnect",
    }


def test_empty():
    status = wait_status(service_for("empty"))
    assert status.state is ReaderState.AVAILABLE
    assert status.info.enroll_stages == 9 and status.enrolled == frozenset()


def test_enrolled():
    status = wait_status(service_for("enrolled"))
    assert status.enrolled == {Finger.RIGHT_INDEX_FINGER, Finger.LEFT_INDEX_FINGER}


def test_swipe_enrollment_reports_swipe_messages():
    service = service_for("swipe")
    rec = Recorder()
    service.enroll(Finger.LEFT_THUMB, rec)
    final = rec.wait()
    assert final.kind is ResultKind.ENROLL_COMPLETED
    assert final.progress == final.total == 5
    assert ResultKind.SWIPE_TOO_SHORT in rec.kinds
    assert wait_status(service).info.scan_type is ScanType.SWIPE


@pytest.mark.parametrize(
    ("name", "state"),
    [("no-reader", ReaderState.NO_READER), ("no-service", ReaderState.SERVICE_MISSING)],
)
def test_missing_reader_or_service(name, state):
    assert wait_status(service_for(name)).state is state


def test_busy():
    rec = Recorder()
    service_for("busy").enroll(Finger.LEFT_THUMB, rec)
    assert rec.wait().kind is ResultKind.READER_BUSY


def test_auth_denied():
    rec = Recorder()
    service_for("auth-denied").delete_all(rec)
    assert rec.wait().kind is ResultKind.AUTH_NOT_GRANTED


def test_flaky_enrollment_still_completes():
    rec = Recorder()
    service_for("flaky").enroll(Finger.LEFT_THUMB, rec)
    assert rec.wait().kind is ResultKind.ENROLL_COMPLETED
    assert {ResultKind.NOT_CENTERED, ResultKind.RETRY_SCAN, ResultKind.REMOVE_AND_RETRY} <= set(
        rec.kinds
    )


def test_disconnect_on_fourth_touch():
    rec = Recorder()
    service_for("disconnect").enroll(Finger.LEFT_THUMB, rec)
    final = rec.wait()
    assert final.kind is ResultKind.DISCONNECTED
    assert final.progress == 3


def test_interactive_scenarios_have_human_delays():
    assert FakeBackend.from_scenario("empty", interactive=True).step_delay > 0
    assert FakeBackend.from_scenario("empty").step_delay == 0


def test_environment_variable_selects_the_fake(monkeypatch):
    monkeypatch.setenv(FAKE_READER_ENV, "enrolled")
    service = create_service()
    assert isinstance(service.backend, FakeBackend)
    assert service.backend.enrolled == {"right-index-finger", "left-index-finger"}


def test_unknown_scenario_lists_valid_names(monkeypatch):
    monkeypatch.setenv(FAKE_READER_ENV, "nope")
    with pytest.raises(ValueError, match="empty"):
        create_service()


def test_without_variable_the_real_backend_is_created_lazily(monkeypatch):
    monkeypatch.delenv(FAKE_READER_ENV, raising=False)
    service = create_service()
    assert isinstance(service.backend, FprintBackend)
    assert service.backend._conn is None  # no bus connection until the first call
