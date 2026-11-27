# SPDX-License-Identifier: GPL-3.0-or-later
import pytest

from fingerprints.core.results import (
    ResultKind as R,
)
from fingerprints.core.results import (
    ScanType,
    classify_dbus_error,
    classify_status,
)

# status string -> (kind, final, advances), from data-model.md
STATUS_TABLE = {
    "enroll-stage-passed": (R.STAGE_PASSED, False, True),
    "enroll-completed": (R.ENROLL_COMPLETED, True, True),
    "enroll-retry-scan": (R.RETRY_SCAN, False, False),
    "verify-retry-scan": (R.RETRY_SCAN, False, False),
    "enroll-swipe-too-short": (R.SWIPE_TOO_SHORT, False, False),
    "verify-swipe-too-short": (R.SWIPE_TOO_SHORT, False, False),
    "enroll-too-fast": (R.TOO_FAST, False, False),
    "verify-too-fast": (R.TOO_FAST, False, False),
    "enroll-finger-not-centered": (R.NOT_CENTERED, False, False),
    "verify-finger-not-centered": (R.NOT_CENTERED, False, False),
    "enroll-remove-and-retry": (R.REMOVE_AND_RETRY, False, False),
    "verify-remove-and-retry": (R.REMOVE_AND_RETRY, False, False),
    "enroll-data-full": (R.DATA_FULL, True, False),
    "enroll-duplicate": (R.DUPLICATE, True, False),
    "enroll-failed": (R.ENROLL_FAILED, True, False),
    "verify-match": (R.MATCH, True, False),
    "verify-no-match": (R.NO_MATCH, True, False),
    "enroll-disconnected": (R.DISCONNECTED, True, False),
    "verify-disconnected": (R.DISCONNECTED, True, False),
    "enroll-unknown-error": (R.UNKNOWN_ERROR, True, False),
    "verify-unknown-error": (R.UNKNOWN_ERROR, True, False),
}


@pytest.mark.parametrize("status", sorted(STATUS_TABLE))
def test_status_classification(status):
    kind, final, advances = STATUS_TABLE[status]
    assert classify_status(status) is kind
    assert kind.final is final
    assert kind.advances is advances


@pytest.mark.parametrize("status", ["", "enroll-something-new", "verify-maybe", "garbage"])
def test_unknown_status_is_unknown_error(status):
    assert classify_status(status) is R.UNKNOWN_ERROR


FPRINT = "net.reactivated.Fprint.Error."
DBUS = "org.freedesktop.DBus.Error."
ERROR_TABLE = {
    FPRINT + "PermissionDenied": R.AUTH_NOT_GRANTED,
    FPRINT + "AlreadyInUse": R.READER_BUSY,
    FPRINT + "NoSuchDevice": R.NO_READER,
    FPRINT + "FingerAlreadyEnrolled": R.FINGER_ALREADY_ENROLLED,
    FPRINT + "NoEnrolledPrints": R.NO_ENROLLED_PRINTS,
    FPRINT + "PrintsNotDeleted": R.DELETE_FAILED,
    FPRINT + "PrintsNotDeletedFromDevice": R.DELETE_FAILED,
    FPRINT + "Internal": R.UNKNOWN_ERROR,
    FPRINT + "ClaimDevice": R.UNKNOWN_ERROR,
    FPRINT + "InvalidFingername": R.UNKNOWN_ERROR,
    DBUS + "ServiceUnknown": R.SERVICE_MISSING,
    DBUS + "NameHasNoOwner": R.SERVICE_MISSING,
    DBUS + "SpawnFailed": R.SERVICE_MISSING,
    DBUS + "Spawn.ChildExited": R.SERVICE_MISSING,
    "com.example.Whatever": R.UNKNOWN_ERROR,
    "": R.UNKNOWN_ERROR,
}


@pytest.mark.parametrize("name", sorted(ERROR_TABLE))
def test_dbus_error_classification(name):
    assert classify_dbus_error(name) is ERROR_TABLE[name]


def test_kinds_not_produced_by_the_reader_are_final():
    non_final = {
        R.READY,
        R.STAGE_PASSED,
        R.RETRY_SCAN,
        R.SWIPE_TOO_SHORT,
        R.TOO_FAST,
        R.NOT_CENTERED,
        R.REMOVE_AND_RETRY,
    }
    for kind in R:
        assert kind.final is (kind not in non_final)


def test_scan_type_from_fprintd():
    assert ScanType.from_fprintd("press") is ScanType.PRESS
    assert ScanType.from_fprintd("swipe") is ScanType.SWIPE
    assert ScanType.from_fprintd("other") is ScanType.UNKNOWN
