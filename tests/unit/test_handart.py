# SPDX-License-Identifier: GPL-3.0-or-later
"""The hands artwork follows contracts/hand-art.md."""

from pathlib import Path

import pytest

from fingerprints.core.fingers import Finger, Hand
from fingerprints.core.handart import load_hand_art

ROOT = Path(__file__).resolve().parents[2]
SVG = ROOT / "data" / "hands" / "hands.svg"


def minimal_svg(skip: str = "", extra: str = "") -> bytes:
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 440">']
    for pid in ("palm-left", "palm-right"):
        if pid != skip:
            parts.append(f'<path id="{pid}" d="M 0 0 L 10 0 L 10 10 Z"/>')
    for finger in Finger:
        f = finger.id
        for pid in (f, f"{f}-tip", *(f"{f}-ridge-{i}" for i in range(1, 5))):
            if pid != skip:
                parts.append(f'<path id="{pid}" d="M 1 1 L 2 2"/>')
        if f"{f}-badge" != skip:
            parts.append(f'<circle id="{f}-badge" cx="5" cy="6" r="9"/>')
    parts.append(extra)
    parts.append("</svg>")
    return "".join(parts).encode()


def test_repository_artwork_is_valid():
    art = load_hand_art(SVG)
    assert art.viewbox == (0.0, 0.0, 800.0, 440.0)
    assert set(art.palms) == {Hand.LEFT, Hand.RIGHT}
    assert set(art.fingers) == set(Finger)
    for finger, fa in art.fingers.items():
        assert fa.outline.startswith("M"), finger
        assert fa.tip.startswith("M"), finger
        assert len(fa.ridges) >= 4, finger
        x, y = fa.badge
        assert 0 <= x <= 800 and 0 <= y <= 440


def test_left_hand_is_on_the_left():
    art = load_hand_art(SVG)
    assert art.hand_of(Finger.LEFT_THUMB) is Hand.LEFT
    left_x = art.fingers[Finger.LEFT_INDEX_FINGER].badge[0]
    right_x = art.fingers[Finger.RIGHT_INDEX_FINGER].badge[0]
    assert left_x < 400 < right_x


def test_accepts_bytes_and_orders_ridges_numerically():
    svg = minimal_svg().replace(
        b'id="left-thumb-ridge-4" d="M 1 1 L 2 2"', b'id="left-thumb-ridge-4" d="M 4 4 L 5 5"'
    )
    svg = svg.replace(b"</svg>", b'<path id="left-thumb-ridge-10" d="M 9 9 L 9 9"/></svg>')
    art = load_hand_art(svg)
    ridges = art.fingers[Finger.LEFT_THUMB].ridges
    assert ridges[3] == "M 4 4 L 5 5"
    assert ridges[-1] == "M 9 9 L 9 9"
    assert art.fingers[Finger.LEFT_THUMB].badge == (5.0, 6.0)


@pytest.mark.parametrize("missing", ["palm-right", "left-thumb", "right-index-finger-tip"])
def test_missing_ids_are_reported(missing):
    with pytest.raises(ValueError, match=missing):
        load_hand_art(minimal_svg(skip=missing))


def test_too_few_ridges_are_reported():
    with pytest.raises(ValueError, match="left-thumb-ridge"):
        load_hand_art(minimal_svg(skip="left-thumb-ridge-4"))


def test_transforms_are_rejected():
    svg = minimal_svg().replace(
        b'<path id="left-thumb" ', b'<path id="left-thumb" transform="rotate(10)" '
    )
    with pytest.raises(ValueError, match="transform"):
        load_hand_art(svg)


def test_group_transforms_are_rejected():
    svg = (
        minimal_svg()
        .replace(b'<path id="palm-left"', b'<g transform="translate(1 1)"><path id="palm-left"')
        .replace(
            b'id="palm-left" d="M 0 0 L 10 0 L 10 10 Z"/>',
            b'id="palm-left" d="M 0 0 L 10 0 L 10 10 Z"/></g>',
        )
    )
    with pytest.raises(ValueError, match="transform"):
        load_hand_art(svg)
