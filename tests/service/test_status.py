# SPDX-License-Identifier: GPL-3.0-or-later
"""US1: is there a reader, and which fingers are enrolled?"""

from conftest import run_until
from fingerprints.core.fingers import Finger
from fingerprints.core.models import ReaderState
from fingerprints.core.results import ResultKind, ScanType
from service.helpers import Recorder, make_service, wait_status


def test_available_reader_with_one_finger():
    service, fake = make_service(name="Synaptics Sensors", enrolled={"right-index-finger"})
    status = wait_status(service)
    assert status.state is ReaderState.AVAILABLE
    assert status.info.name == "Synaptics Sensors"
    assert status.info.scan_type is ScanType.PRESS
    assert status.info.enroll_stages == 9
    assert status.enrolled == {Finger.RIGHT_INDEX_FINGER}
    assert status.message == ""


def test_no_fingers_is_an_empty_list_not_an_error():
    service, _ = make_service()
    status = wait_status(service)
    assert status.state is ReaderState.AVAILABLE
    assert status.enrolled == frozenset()


def test_no_reader():
    service, _ = make_service(no_reader=True)
    status = wait_status(service)
    assert status.state is ReaderState.NO_READER
    assert status.result is ResultKind.NO_READER
    assert status.message


def test_service_missing():
    service, _ = make_service(service_missing=True)
    status = wait_status(service)
    assert status.state is ReaderState.SERVICE_MISSING
    assert "not installed" in status.message
    # No distribution-specific command here: it comes from core/distro.py (FR-016).
    assert "apt" not in status.message


def test_stages_are_read_while_claimed_then_released():
    service, fake = make_service()
    wait_status(service)
    assert fake.calls == ["get_device", "list_enrolled", "claim", "get_info", "release"]
    assert not fake.claimed and not service.busy


def test_busy_reader_still_reports_without_stages():
    service, fake = make_service(errors={"claim": ResultKind.READER_BUSY})
    status = wait_status(service)
    assert status.state is ReaderState.AVAILABLE
    assert status.info.enroll_stages is None
    assert "release" not in fake.calls


def test_unknown_stage_count_is_none():
    service, _ = make_service(enroll_stages=-1)
    assert wait_status(service).info.enroll_stages is None


def test_status_during_an_operation_uses_known_data_without_touching_the_reader():
    service, fake = make_service(
        enrolled={"left-thumb"},
        verify_script=["verify-retry-scan"] * 20 + ["verify-match"],
        step_delay=0.05,
    )
    first = wait_status(service)
    rec = Recorder()
    service.verify(None, rec)
    run_until(lambda: "verify_start" in fake.calls)
    calls = len(fake.calls)
    during = wait_status(service)
    assert during == first
    assert len(fake.calls) == calls


def test_status_during_operation_without_known_data():
    service, fake = make_service(
        enrolled={"left-thumb"}, verify_script=["verify-match"], step_delay=0.5
    )
    service.verify(None, Recorder())
    status = wait_status(service)
    assert status.state is ReaderState.ERROR
    assert status.result is ResultKind.OPERATION_IN_PROGRESS
