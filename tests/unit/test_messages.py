# SPDX-License-Identifier: GPL-3.0-or-later
import itertools

import pytest

from fingerprints.core.messages import message_for
from fingerprints.core.models import OperationKind
from fingerprints.core.results import ResultKind, ScanType

OPERATIONS = [None, *OperationKind]
FORBIDDEN = ["net.reactivated", "enroll-", "verify-", "_"]


@pytest.mark.parametrize(
    ("kind", "operation", "scan_type"),
    list(itertools.product(ResultKind, OPERATIONS, ScanType)),
)
def test_every_combination_has_a_guiding_message(kind, operation, scan_type):
    text = message_for(kind, operation, scan_type)
    assert text.strip()
    for token in FORBIDDEN:
        assert token not in text


@pytest.mark.parametrize("kind", [ResultKind.RETRY_SCAN, ResultKind.STAGE_PASSED])
def test_press_and_swipe_readers_get_different_instructions(kind):
    press = message_for(kind, OperationKind.ENROLL, ScanType.PRESS).lower()
    swipe = message_for(kind, OperationKind.ENROLL, ScanType.SWIPE).lower()
    assert "touch" in press
    assert "swipe" in swipe


def test_reference_messages():
    assert message_for(ResultKind.NOT_CENTERED) == "Center your finger on the reader."
    assert (
        message_for(ResultKind.ENROLL_COMPLETED, OperationKind.ENROLL)
        == "Done! Your fingerprint has been enrolled."
    )


def test_delete_all_has_its_own_confirmation():
    one = message_for(ResultKind.DELETED, OperationKind.DELETE)
    all_ = message_for(ResultKind.DELETED, OperationKind.DELETE_ALL)
    assert one != all_
