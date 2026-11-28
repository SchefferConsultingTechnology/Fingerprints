#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the first version of data/hands/hands.svg (development tool).

The SVG follows specs/002-gnome-mvp-ui/contracts/hand-art.md and may be refined later in
Inkscape; this script only provides a clean, consistent starting point. Proportions follow the
reference in docs/referencias/ (palms facing the viewer, thumbs outward, left hand on the left).

Usage: tools/gen-hands-svg.py > data/hands/hands.svg
"""

import math

VIEW_W, VIEW_H = 800, 440
KAPPA = 0.5523  # cubic approximation of a quarter circle
BASE_EXTENSION = 34  # finger length hidden under the palm
RIDGES = 6

# Left hand, palm view. (finger, base x, base y, tilt in degrees (+ = tip to the right),
# length from base to tip, width)
LEFT_FINGERS = [
    ("thumb", 138, 338, -56, 120, 46),
    ("index-finger", 152, 226, -9, 150, 40),
    ("middle-finger", 199, 214, -2, 172, 42),
    ("ring-finger", 245, 221, 6, 158, 40),
    ("little-finger", 286, 242, 15, 120, 35),
]

# Palm outline of the left hand as (command, points...) with absolute coordinates.
LEFT_PALM = [
    ("M", (124, 238)),
    ("C", (168, 214), (252, 212), (306, 252)),
    ("C", (314, 300), (304, 336), (298, 352)),
    ("C", (288, 386), (280, 412), (276, 440)),
    ("L", (158, 440)),
    ("C", (152, 404), (132, 372), (122, 336)),
    ("C", (112, 300), (114, 262), (124, 238)),
    ("Z",),
]


def fmt(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def pt(p) -> str:
    return f"{fmt(p[0])} {fmt(p[1])}"


class Finger:
    def __init__(self, bx, by, tilt, length, width):
        self.bx, self.by = bx, by
        a = math.radians(tilt)
        self.up = (math.sin(a), -math.cos(a))
        self.right = (math.cos(a), math.sin(a))
        self.length, self.half = length, width / 2

    def world(self, u: float, v: float):
        """Local (u lateral, v along the finger from its base) to view coordinates."""
        return (
            self.bx + u * self.right[0] + v * self.up[0],
            self.by + u * self.right[1] + v * self.up[1],
        )

    def _cap(self) -> list[str]:
        h, top = self.half, self.length
        k = KAPPA * h
        w = self.world
        return [
            f"C {pt(w(h, top - h + k))} {pt(w(k, top))} {pt(w(0, top))}",
            f"C {pt(w(-k, top))} {pt(w(-h, top - h + k))} {pt(w(-h, top - h))}",
        ]

    def outline(self) -> str:
        h, w = self.half, self.world
        return " ".join(
            [
                f"M {pt(w(-h, -BASE_EXTENSION))}",
                f"L {pt(w(h, -BASE_EXTENSION))}",
                f"L {pt(w(h, self.length - h))}",
                *self._cap(),
                "Z",
            ]
        )

    def tip(self) -> str:
        h, w = self.half, self.world
        start = self.length - 2 * h * 0.98
        return " ".join(
            [
                f"M {pt(w(-h, start))}",
                f"L {pt(w(h, start))}",
                f"L {pt(w(h, self.length - h))}",
                *self._cap(),
                "Z",
            ]
        )

    def ridges(self) -> list[str]:
        """Open loops around the tip centre, like a fingerprint whorl (inner first)."""
        cv = self.length - self.half * 1.05
        paths = []
        for i in range(1, RIDGES + 1):
            r = 3.3 * i
            opening = 150 - 8 * i  # inner ridges are more closed
            start, end = -180 + opening / 2, 180 - opening / 2
            points = []
            steps = 28
            for s in range(steps + 1):
                phi = math.radians(start + (end - start) * s / steps)
                points.append(self.world(r * math.sin(phi), cv + 1.15 * r * math.cos(phi)))
            paths.append("M " + " L ".join(pt(p) for p in points))
        return paths

    def badge(self):
        return self.world(self.half * 0.95, self.length - self.half * 0.1)


def mirror_path(d: str) -> str:
    """Mirror a path made of absolute "x y" pairs around the vertical centre line."""
    out, numbers = [], []
    for token in d.split():
        if token.isalpha():
            out.append(token)
            continue
        numbers.append(float(token))
        if len(numbers) == 2:
            out.append(pt((VIEW_W - numbers[0], numbers[1])))
            numbers = []
    return " ".join(out)


def palm_path(commands) -> str:
    parts = []
    for command, *points in commands:
        parts.append(" ".join([command, *(pt(p) for p in points)]))
    return " ".join(parts)


def element_lines() -> list[str]:
    lines = []
    left_palm = palm_path(LEFT_PALM)
    lines.append(f'  <path id="palm-left" d="{left_palm}"/>')
    lines.append(f'  <path id="palm-right" d="{mirror_path(left_palm)}"/>')
    for side in ("left", "right"):
        for name, bx, by, tilt, length, width in LEFT_FINGERS:
            finger = Finger(bx, by, tilt, length, width)
            fid = f"{side}-{name}"
            outline, tip, ridges = finger.outline(), finger.tip(), finger.ridges()
            bx_, by_ = finger.badge()
            if side == "right":
                outline, tip = mirror_path(outline), mirror_path(tip)
                ridges = [mirror_path(r) for r in ridges]
                bx_ = VIEW_W - bx_
            lines.append(f'  <g id="{fid}-group">')
            lines.append(f'    <path id="{fid}" d="{outline}"/>')
            lines.append(f'    <path id="{fid}-tip" d="{tip}"/>')
            for i, ridge in enumerate(ridges, start=1):
                lines.append(f'    <path id="{fid}-ridge-{i}" class="ridge" d="{ridge}"/>')
            lines.append(f'    <circle id="{fid}-badge" cx="{fmt(bx_)}" cy="{fmt(by_)}" r="9"/>')
            lines.append("  </g>")
    return lines


def main() -> None:
    print('<?xml version="1.0" encoding="UTF-8"?>')
    print("<!-- SPDX-License-Identifier: GPL-3.0-or-later -->")
    print("<!-- Arte autoral do projeto Fingerprints. Contrato: specs/002-gnome-mvp-ui/")
    print("     contracts/hand-art.md. Primeira versão gerada por tools/gen-hands-svg.py. -->")
    print(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW_W} {VIEW_H}" '
        f'width="{VIEW_W}" height="{VIEW_H}">'
    )
    print(
        "  <style>path{fill:#f2d3c0;stroke:#7a5a48;stroke-width:2}"
        ".ridge{fill:none;stroke:#b07a60;stroke-width:1.5}"
        "circle{fill:#3584e4}</style>"
    )
    for line in element_lines():
        print(line)
    print("</svg>")


if __name__ == "__main__":
    main()
