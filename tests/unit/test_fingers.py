# SPDX-License-Identifier: GPL-3.0-or-later
import pytest

from fingerprints.core.fingers import Finger, Hand

EXPECTED_IDS = [
    "left-thumb",
    "left-index-finger",
    "left-middle-finger",
    "left-ring-finger",
    "left-little-finger",
    "right-thumb",
    "right-index-finger",
    "right-middle-finger",
    "right-ring-finger",
    "right-little-finger",
]


def test_ten_fingers_in_stable_order_with_fprintd_ids():
    assert [f.value for f in Finger] == EXPECTED_IDS


def test_hand_is_derived_from_id():
    for finger in Finger:
        expected = Hand.LEFT if finger.value.startswith("left-") else Hand.RIGHT
        assert finger.hand is expected


def test_from_id_accepts_fprintd_names():
    assert Finger.from_id("right-index-finger") is Finger.RIGHT_INDEX_FINGER


@pytest.mark.parametrize("bad", ["any", "", "right-index", "toe"])
def test_from_id_rejects_unknown_names(bad):
    with pytest.raises(ValueError):
        Finger.from_id(bad)


def test_every_finger_has_a_label():
    labels = [f.label() for f in Finger]
    assert all(labels)
    assert len(set(labels)) == 10
    assert Finger.RIGHT_INDEX_FINGER.label() == "Right index finger"
