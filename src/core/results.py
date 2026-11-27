# SPDX-License-Identifier: GPL-3.0-or-later
"""Language-independent classification of everything fprintd can answer.

See specs/001-fprintd-reader-core/data-model.md (ResultKind table).
"""

from enum import Enum


class ScanType(Enum):
    PRESS = "press"
    SWIPE = "swipe"
    UNKNOWN = "unknown"

    @classmethod
    def from_fprintd(cls, value: str) -> "ScanType":
        try:
            return cls(value)
        except ValueError:
            return cls.UNKNOWN


class ResultKind(Enum):
    # The reader is waiting for a finger (emitted by the core, not by fprintd)
    READY = "ready"
    # Reader answers
    STAGE_PASSED = "stage-passed"
    ENROLL_COMPLETED = "enroll-completed"
    RETRY_SCAN = "retry-scan"
    SWIPE_TOO_SHORT = "swipe-too-short"
    TOO_FAST = "too-fast"
    NOT_CENTERED = "not-centered"
    REMOVE_AND_RETRY = "remove-and-retry"
    DATA_FULL = "data-full"
    DUPLICATE = "duplicate"
    ENROLL_FAILED = "enroll-failed"
    MATCH = "match"
    NO_MATCH = "no-match"
    DISCONNECTED = "disconnected"
    UNKNOWN_ERROR = "unknown-error"
    # Service, permission and core situations
    AUTH_NOT_GRANTED = "auth-not-granted"
    READER_BUSY = "reader-busy"
    NO_READER = "no-reader"
    SERVICE_MISSING = "service-missing"
    OPERATION_IN_PROGRESS = "operation-in-progress"
    FINGER_ALREADY_ENROLLED = "finger-already-enrolled"
    NO_ENROLLED_PRINTS = "no-enrolled-prints"
    FINGER_NOT_ENROLLED = "finger-not-enrolled"
    DELETE_FAILED = "delete-failed"
    DELETED = "deleted"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

    @property
    def final(self) -> bool:
        """True when this result ends the operation."""
        return self not in _NON_FINAL

    @property
    def advances(self) -> bool:
        """True when this result counts as one accepted touch during enrollment."""
        return self in (ResultKind.STAGE_PASSED, ResultKind.ENROLL_COMPLETED)

    @property
    def succeeded(self) -> bool:
        return self in (ResultKind.ENROLL_COMPLETED, ResultKind.MATCH, ResultKind.DELETED)


_NON_FINAL = frozenset(
    {
        ResultKind.READY,
        ResultKind.STAGE_PASSED,
        ResultKind.RETRY_SCAN,
        ResultKind.SWIPE_TOO_SHORT,
        ResultKind.TOO_FAST,
        ResultKind.NOT_CENTERED,
        ResultKind.REMOVE_AND_RETRY,
    }
)

_STATUS_SUFFIXES = {
    "completed": ResultKind.ENROLL_COMPLETED,
    "failed": ResultKind.ENROLL_FAILED,
    "stage-passed": ResultKind.STAGE_PASSED,
    "retry-scan": ResultKind.RETRY_SCAN,
    "swipe-too-short": ResultKind.SWIPE_TOO_SHORT,
    "too-fast": ResultKind.TOO_FAST,
    "finger-not-centered": ResultKind.NOT_CENTERED,
    "remove-and-retry": ResultKind.REMOVE_AND_RETRY,
    "data-full": ResultKind.DATA_FULL,
    "duplicate": ResultKind.DUPLICATE,
    "match": ResultKind.MATCH,
    "no-match": ResultKind.NO_MATCH,
    "disconnected": ResultKind.DISCONNECTED,
    "unknown-error": ResultKind.UNKNOWN_ERROR,
}

_ENROLL_ONLY = {"completed", "failed", "stage-passed", "data-full", "duplicate"}
_VERIFY_ONLY = {"match", "no-match"}


def classify_status(status: str) -> ResultKind:
    """Classify an ``EnrollStatus``/``VerifyStatus`` result string."""
    prefix, _, suffix = status.partition("-")
    kind = _STATUS_SUFFIXES.get(suffix)
    if kind is None or prefix not in ("enroll", "verify"):
        return ResultKind.UNKNOWN_ERROR
    if (prefix == "enroll" and suffix in _VERIFY_ONLY) or (
        prefix == "verify" and suffix in _ENROLL_ONLY
    ):
        return ResultKind.UNKNOWN_ERROR
    return kind


FPRINT_ERROR = "net.reactivated.Fprint.Error."
ERROR_PERMISSION_DENIED = FPRINT_ERROR + "PermissionDenied"
ERROR_ALREADY_IN_USE = FPRINT_ERROR + "AlreadyInUse"
ERROR_NO_SUCH_DEVICE = FPRINT_ERROR + "NoSuchDevice"
ERROR_FINGER_ALREADY_ENROLLED = FPRINT_ERROR + "FingerAlreadyEnrolled"
ERROR_NO_ENROLLED_PRINTS = FPRINT_ERROR + "NoEnrolledPrints"
ERROR_PRINTS_NOT_DELETED = FPRINT_ERROR + "PrintsNotDeleted"
ERROR_PRINTS_NOT_DELETED_FROM_DEVICE = FPRINT_ERROR + "PrintsNotDeletedFromDevice"
ERROR_CLAIM_DEVICE = FPRINT_ERROR + "ClaimDevice"
ERROR_INTERNAL = FPRINT_ERROR + "Internal"
ERROR_INVALID_FINGERNAME = FPRINT_ERROR + "InvalidFingername"
ERROR_NO_ACTION_IN_PROGRESS = FPRINT_ERROR + "NoActionInProgress"
DBUS_SERVICE_UNKNOWN = "org.freedesktop.DBus.Error.ServiceUnknown"

_DBUS_ERRORS = {
    ERROR_PERMISSION_DENIED: ResultKind.AUTH_NOT_GRANTED,
    ERROR_ALREADY_IN_USE: ResultKind.READER_BUSY,
    ERROR_NO_SUCH_DEVICE: ResultKind.NO_READER,
    ERROR_FINGER_ALREADY_ENROLLED: ResultKind.FINGER_ALREADY_ENROLLED,
    ERROR_NO_ENROLLED_PRINTS: ResultKind.NO_ENROLLED_PRINTS,
    ERROR_PRINTS_NOT_DELETED: ResultKind.DELETE_FAILED,
    ERROR_PRINTS_NOT_DELETED_FROM_DEVICE: ResultKind.DELETE_FAILED,
    DBUS_SERVICE_UNKNOWN: ResultKind.SERVICE_MISSING,
    "org.freedesktop.DBus.Error.NameHasNoOwner": ResultKind.SERVICE_MISSING,
}

# Raw error names the simulated reader uses for each kind (for realistic diagnostics).
RAW_ERROR_FOR_KIND = {kind: name for name, kind in _DBUS_ERRORS.items()}
RAW_ERROR_FOR_KIND[ResultKind.UNKNOWN_ERROR] = ERROR_INTERNAL


def classify_dbus_error(name: str) -> ResultKind:
    """Classify a D-Bus error name returned by fprintd or the message bus."""
    if name in _DBUS_ERRORS:
        return _DBUS_ERRORS[name]
    if name.startswith("org.freedesktop.DBus.Error.Spawn"):
        return ResultKind.SERVICE_MISSING
    return ResultKind.UNKNOWN_ERROR
