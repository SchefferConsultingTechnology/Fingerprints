# SPDX-License-Identifier: GPL-3.0-or-later
"""The ten fingers, with the ids used by fprintd and translated labels."""

from enum import Enum

from .i18n import N_, _


class Hand(Enum):
    LEFT = "left"
    RIGHT = "right"


class Finger(Enum):
    LEFT_THUMB = "left-thumb"
    LEFT_INDEX_FINGER = "left-index-finger"
    LEFT_MIDDLE_FINGER = "left-middle-finger"
    LEFT_RING_FINGER = "left-ring-finger"
    LEFT_LITTLE_FINGER = "left-little-finger"
    RIGHT_THUMB = "right-thumb"
    RIGHT_INDEX_FINGER = "right-index-finger"
    RIGHT_MIDDLE_FINGER = "right-middle-finger"
    RIGHT_RING_FINGER = "right-ring-finger"
    RIGHT_LITTLE_FINGER = "right-little-finger"

    @property
    def id(self) -> str:
        return self.value

    @property
    def hand(self) -> Hand:
        return Hand.LEFT if self.value.startswith("left-") else Hand.RIGHT

    def label(self) -> str:
        return _(_LABELS[self])

    @classmethod
    def from_id(cls, finger_id: str) -> "Finger":
        try:
            return cls(finger_id)
        except ValueError:
            raise ValueError(f"unknown finger id: {finger_id!r}") from None


_LABELS = {
    Finger.LEFT_THUMB: N_("Left thumb"),
    Finger.LEFT_INDEX_FINGER: N_("Left index finger"),
    Finger.LEFT_MIDDLE_FINGER: N_("Left middle finger"),
    Finger.LEFT_RING_FINGER: N_("Left ring finger"),
    Finger.LEFT_LITTLE_FINGER: N_("Left little finger"),
    Finger.RIGHT_THUMB: N_("Right thumb"),
    Finger.RIGHT_INDEX_FINGER: N_("Right index finger"),
    Finger.RIGHT_MIDDLE_FINGER: N_("Right middle finger"),
    Finger.RIGHT_RING_FINGER: N_("Right ring finger"),
    Finger.RIGHT_LITTLE_FINGER: N_("Right little finger"),
}
