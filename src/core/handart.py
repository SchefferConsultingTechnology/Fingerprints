# SPDX-License-Identifier: GPL-3.0-or-later
"""Read the hands artwork (data/hands/hands.svg) into plain geometry.

Only path data and badge positions are read; colours come from the UI theme. The format is
described in specs/002-gnome-mvp-ui/contracts/hand-art.md. No UI toolkit is used here, so any
interface (GNOME now, KDE later) can draw the same artwork.
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .fingers import Finger, Hand

SVG_NS = "{http://www.w3.org/2000/svg}"
MIN_RIDGES = 4
_RIDGE = re.compile(r"^(?P<finger>.+)-ridge-(?P<n>\d+)$")


@dataclass(frozen=True)
class FingerArt:
    outline: str
    tip: str
    ridges: tuple[str, ...]
    badge: tuple[float, float]


@dataclass(frozen=True)
class HandArt:
    viewbox: tuple[float, float, float, float]
    palms: dict[Hand, str]
    fingers: dict[Finger, FingerArt]

    def hand_of(self, finger: Finger) -> Hand:
        return finger.hand


def _local(tag: str) -> str:
    return tag[len(SVG_NS) :] if tag.startswith(SVG_NS) else tag


def load_hand_art(source: str | Path | bytes) -> HandArt:
    """Load and validate the artwork from a file path or the SVG bytes."""
    root = ET.fromstring(source) if isinstance(source, bytes) else ET.parse(source).getroot()

    problems: list[str] = []
    viewbox_text = root.get("viewBox")
    if not viewbox_text:
        raise ValueError("hands artwork: the <svg> element needs a viewBox")
    viewbox = tuple(float(v) for v in viewbox_text.replace(",", " ").split())
    if len(viewbox) != 4:
        raise ValueError(f"hands artwork: invalid viewBox {viewbox_text!r}")

    paths: dict[str, str] = {}
    circles: dict[str, tuple[float, float]] = {}

    def walk(element, inherited_transform: bool) -> None:
        has_transform = inherited_transform or element.get("transform") is not None
        element_id = element.get("id")
        tag = _local(element.tag)
        if element_id and tag in ("path", "circle") and has_transform:
            problems.append(f"{element_id} uses a transform (apply it to the path first)")
        if element_id and tag == "path":
            paths[element_id] = " ".join(element.get("d", "").split())
        elif element_id and tag == "circle":
            circles[element_id] = (float(element.get("cx", 0)), float(element.get("cy", 0)))
        for child in element:
            walk(child, has_transform)

    walk(root, False)

    ridges: dict[str, list[tuple[int, str]]] = {}
    for element_id, d in paths.items():
        match = _RIDGE.match(element_id)
        if match:
            ridges.setdefault(match["finger"], []).append((int(match["n"]), d))

    def need_path(element_id: str) -> str:
        if element_id not in paths:
            problems.append(f"missing <path id={element_id!r}>")
            return ""
        return paths[element_id]

    palms = {Hand.LEFT: need_path("palm-left"), Hand.RIGHT: need_path("palm-right")}
    fingers: dict[Finger, FingerArt] = {}
    for finger in Finger:
        fid = finger.id
        outline, tip = need_path(fid), need_path(f"{fid}-tip")
        finger_ridges = tuple(d for _, d in sorted(ridges.get(fid, [])))
        if len(finger_ridges) < MIN_RIDGES:
            problems.append(f"{fid}-ridge-1..{MIN_RIDGES}: need at least {MIN_RIDGES} ridges")
        badge = circles.get(f"{fid}-badge")
        if badge is None:
            problems.append(f"missing <circle id={fid + '-badge'!r}>")
            badge = (0.0, 0.0)
        fingers[finger] = FingerArt(outline, tip, finger_ridges, badge)

    if problems:
        raise ValueError("hands artwork is invalid:\n- " + "\n- ".join(problems))
    return HandArt(viewbox=viewbox, palms=palms, fingers=fingers)
