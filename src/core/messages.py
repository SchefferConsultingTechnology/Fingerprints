# SPDX-License-Identifier: GPL-3.0-or-later
"""Guiding messages: every result tells the person what to do next.

msgids are English; translations live in po/. Texts follow the table in the
orientation document (docs/), Principle III of the constitution.
"""

from .i18n import N_, _
from .models import OperationKind
from .results import ResultKind as R
from .results import ScanType

E = OperationKind.ENROLL
V = OperationKind.VERIFY
D = OperationKind.DELETE
DA = OperationKind.DELETE_ALL
PRESS = ScanType.PRESS
SWIPE = ScanType.SWIPE

GENERIC = N_("Something went wrong. Let's try again.")

# Lookup order: (kind, operation, scan_type), (kind, None, scan_type),
# (kind, operation, None), (kind, None, None). UNKNOWN scan type uses the "press" text.
_MESSAGES: dict[tuple, str] = {
    (R.READY, E, PRESS): N_("Touch the reader with the finger you chose."),
    (R.READY, E, SWIPE): N_("Swipe the finger you chose over the reader."),
    (R.READY, V, PRESS): N_("Touch the reader with the finger you want to test."),
    (R.READY, V, SWIPE): N_("Swipe the finger you want to test over the reader."),
    (R.READY, None, None): N_("The reader is ready."),
    (R.STAGE_PASSED, None, PRESS): N_("Great! Lift your finger and touch the reader again."),
    (R.STAGE_PASSED, None, SWIPE): N_("Great! Swipe your finger again."),
    (R.ENROLL_COMPLETED, None, None): N_("Done! Your fingerprint has been enrolled."),
    (R.RETRY_SCAN, None, PRESS): N_("Couldn't read your finger. Touch the reader again."),
    (R.RETRY_SCAN, None, SWIPE): N_("Couldn't read your finger. Swipe it again."),
    (R.SWIPE_TOO_SHORT, None, None): N_("Swipe your whole finger, a little more slowly."),
    (R.TOO_FAST, None, PRESS): N_("Too fast. Keep your finger on the reader a little longer."),
    (R.TOO_FAST, None, SWIPE): N_("Too fast. Swipe your finger a little more slowly."),
    (R.NOT_CENTERED, None, None): N_("Center your finger on the reader."),
    (R.REMOVE_AND_RETRY, None, None): N_("Lift your finger and try again."),
    (R.DATA_FULL, None, None): N_("The reader is out of space. Delete a fingerprint first."),
    (R.DUPLICATE, None, None): N_(
        "This fingerprint is already enrolled, maybe as another finger. Use the finger you "
        "chose, or delete the existing fingerprint first."
    ),
    (R.ENROLL_FAILED, None, None): N_("Enrollment failed. Let's start over."),
    (R.MATCH, None, None): N_("Fingerprint recognized!"),
    (R.NO_MATCH, None, None): N_("Fingerprint not recognized. Try again with the same finger."),
    (R.DISCONNECTED, None, None): N_("The reader was disconnected. Reconnect it and try again."),
    (R.UNKNOWN_ERROR, E, None): N_("Enrollment failed. Let's start over."),
    (R.UNKNOWN_ERROR, None, None): GENERIC,
    (R.AUTH_NOT_GRANTED, None, None): N_(
        "The action was not authorized. Try again and enter your password when the system "
        "asks. If no password is requested, ask an administrator for permission."
    ),
    (R.READER_BUSY, None, None): N_(
        "The reader is being used by another program. Close it and try again."
    ),
    (R.NO_READER, None, None): N_(
        "No fingerprint reader was found. Check that it is connected and that it is supported."
    ),
    (R.SERVICE_MISSING, None, None): N_(
        "The fingerprint service is not installed. Install the fprintd package (on Debian or "
        "Ubuntu: sudo apt install fprintd libpam-fprintd)."
    ),
    (R.OPERATION_IN_PROGRESS, None, None): N_(
        "Another fingerprint operation is in progress. Wait for it to finish."
    ),
    (R.FINGER_ALREADY_ENROLLED, None, None): N_(
        "This finger already has a fingerprint. Replacing it deletes the current one first."
    ),
    (R.NO_ENROLLED_PRINTS, None, None): N_(
        "There are no fingerprints to test. Enroll a finger first."
    ),
    (R.FINGER_NOT_ENROLLED, V, None): N_(
        "This finger has no fingerprint yet. Enroll it first or choose another finger."
    ),
    (R.FINGER_NOT_ENROLLED, None, None): N_(
        "This finger has no fingerprint, so there is nothing to delete."
    ),
    (R.DELETE_FAILED, None, None): N_("The fingerprint could not be deleted. Try again."),
    (R.DELETED, DA, None): N_("All fingerprints were deleted."),
    (R.DELETED, None, None): N_("Fingerprint deleted."),
    (R.TIMEOUT, None, None): N_(
        "No finger was detected for a while, so the reader was released. Try again when you "
        "are ready."
    ),
    (R.CANCELLED, None, None): N_("Cancelled. You can start again at any time."),
}


def message_for(
    kind: R,
    operation: OperationKind | None = None,
    scan_type: ScanType = ScanType.UNKNOWN,
) -> str:
    """Return the translated guiding message for a result."""
    scan = SWIPE if scan_type is SWIPE else PRESS
    for key in (
        (kind, operation, scan),
        (kind, None, scan),
        (kind, operation, None),
        (kind, None, None),
    ):
        text = _MESSAGES.get(key)
        if text is not None:
            return _(text)
    return _(GENERIC)
