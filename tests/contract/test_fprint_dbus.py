# SPDX-License-Identifier: GPL-3.0-or-later
"""FprintBackend against a fake fprintd on a private bus (contracts/backend.md)."""

import pytest

from conftest import run_until
from contract.fake_fprintd import DEVICE_PATH, FPRINT_ERROR, client, fprintd, test_bus  # noqa: F401
from fingerprints.core.backend import BackendError
from fingerprints.core.fprint import FprintBackend
from fingerprints.core.models import ReaderInfo
from fingerprints.core.results import ResultKind, ScanType


def call(method, *args, timeout=2.0):
    box = []
    method(*args, box.append)
    run_until(lambda: box, timeout)
    return box[0]


@pytest.fixture
def backend(client):  # noqa: F811
    return FprintBackend(client)


# ----------------------------------------------------------------- US1: query


def test_get_device(backend, fprintd):  # noqa: F811
    assert call(backend.get_device) == DEVICE_PATH


def test_no_device(backend, fprintd):  # noqa: F811
    fprintd.errors["GetDefaultDevice"] = FPRINT_ERROR + "NoSuchDevice"
    result = call(backend.get_device)
    assert isinstance(result, BackendError)
    assert result.kind is ResultKind.NO_READER
    assert result.raw == FPRINT_ERROR + "NoSuchDevice"


def test_service_not_running(backend):
    result = call(backend.get_device)
    assert isinstance(result, BackendError)
    assert result.kind is ResultKind.SERVICE_MISSING


def test_list_enrolled_uses_the_current_user(backend, fprintd):  # noqa: F811
    assert call(backend.list_enrolled, DEVICE_PATH) == ["right-index-finger"]
    assert fprintd.called("ListEnrolledFingers") == [("",)]


def test_list_enrolled_without_prints_is_empty(backend, fprintd):  # noqa: F811
    fprintd.errors["ListEnrolledFingers"] = FPRINT_ERROR + "NoEnrolledPrints"
    assert call(backend.list_enrolled, DEVICE_PATH) == []


def test_claim_release_and_info(backend, fprintd):  # noqa: F811
    assert call(backend.claim, DEVICE_PATH) is None
    assert fprintd.called("Claim") == [("",)]
    info = call(backend.get_info, DEVICE_PATH)
    assert info == ReaderInfo("Synaptics Sensors", ScanType.PRESS, 9)
    assert call(backend.release, DEVICE_PATH) is None
    assert fprintd.called("Release") == [()]


def test_unknown_stages_are_none(backend, fprintd):  # noqa: F811
    fprintd.props["num-enroll-stages"] = -1
    assert call(backend.get_info, DEVICE_PATH).enroll_stages is None


def test_claim_busy(backend, fprintd):  # noqa: F811
    fprintd.errors["Claim"] = FPRINT_ERROR + "AlreadyInUse"
    assert call(backend.claim, DEVICE_PATH).kind is ResultKind.READER_BUSY


# ---------------------------------------------------------------- US3: enroll


def test_enroll_start_stop_and_status_signal(backend, fprintd):  # noqa: F811
    call(backend.claim, DEVICE_PATH)
    statuses = []
    disconnect = backend.connect_status(DEVICE_PATH, lambda *s: statuses.append(s))
    assert call(backend.enroll_start, DEVICE_PATH, "left-thumb") is None
    assert fprintd.called("EnrollStart") == [("left-thumb",)]
    fprintd.emit("EnrollStatus", "enroll-stage-passed", False)
    fprintd.emit("EnrollStatus", "enroll-completed", True)
    run_until(lambda: len(statuses) == 2)
    assert statuses == [
        ("enroll", "enroll-stage-passed", False),
        ("enroll", "enroll-completed", True),
    ]
    disconnect()
    fprintd.emit("EnrollStatus", "enroll-stage-passed", False)
    call(backend.enroll_stop, DEVICE_PATH)  # round-trip: the signal had time to arrive
    assert len(statuses) == 2
    assert fprintd.called("EnrollStop") == [()]


def test_enroll_already_enrolled_finger(backend, fprintd):  # noqa: F811
    fprintd.errors["EnrollStart"] = FPRINT_ERROR + "FingerAlreadyEnrolled"
    assert call(backend.enroll_start, DEVICE_PATH, "x").kind is ResultKind.FINGER_ALREADY_ENROLLED


def test_enroll_permission_denied(backend, fprintd):  # noqa: F811
    fprintd.errors["EnrollStart"] = FPRINT_ERROR + "PermissionDenied"
    assert call(backend.enroll_start, DEVICE_PATH, "x").kind is ResultKind.AUTH_NOT_GRANTED


def test_slow_answer_while_password_dialog_is_open(backend, fprintd):  # noqa: F811
    fprintd.delays["EnrollStart"] = 1.0
    assert call(backend.enroll_start, DEVICE_PATH, "left-thumb", timeout=3.0) is None


# ---------------------------------------------------------------- US4: verify


def test_verify_any_and_status_signal(backend, fprintd):  # noqa: F811
    call(backend.claim, DEVICE_PATH)
    statuses = []
    backend.connect_status(DEVICE_PATH, lambda *s: statuses.append(s))
    assert call(backend.verify_start, DEVICE_PATH, "any") is None
    assert fprintd.called("VerifyStart") == [("any",)]
    fprintd.emit("VerifyStatus", "verify-match", True)
    run_until(lambda: statuses)
    assert statuses == [("verify", "verify-match", True)]
    assert call(backend.verify_stop, DEVICE_PATH) is None


def test_verify_without_prints(backend, fprintd):  # noqa: F811
    fprintd.errors["VerifyStart"] = FPRINT_ERROR + "NoEnrolledPrints"
    assert call(backend.verify_start, DEVICE_PATH, "any").kind is ResultKind.NO_ENROLLED_PRINTS


# ---------------------------------------------------------------- US5: delete


def test_delete_finger_and_all(backend, fprintd):  # noqa: F811
    call(backend.claim, DEVICE_PATH)
    assert call(backend.delete_finger, DEVICE_PATH, "right-index-finger") is None
    assert fprintd.called("DeleteEnrolledFinger") == [("right-index-finger",)]
    assert call(backend.delete_all, DEVICE_PATH) is None
    assert fprintd.called("DeleteEnrolledFingers2") == [()]


def test_delete_failed(backend, fprintd):  # noqa: F811
    fprintd.errors["DeleteEnrolledFinger"] = FPRINT_ERROR + "PrintsNotDeleted"
    result = call(backend.delete_finger, DEVICE_PATH, "right-index-finger")
    assert result.kind is ResultKind.DELETE_FAILED
