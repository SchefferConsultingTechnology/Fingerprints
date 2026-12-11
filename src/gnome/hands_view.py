# SPDX-License-Identifier: GPL-3.0-or-later
"""The two hands: palms drawn by HandsView, each finger an accessible FingerButton.

Geometry comes from data/hands/hands.svg (via core.handart); colours come from the theme
(foreground, light/dark and the system accent colour), so the drawing follows the desktop.
Each finger is a real focusable button: keyboard, screen readers and click areas work like any
GTK button (specs/002-gnome-mvp-ui/research.md R1–R3).
"""

import math
from enum import Enum
from functools import cache, lru_cache

from gi.repository import Adw, Gdk, Gio, GObject, Graphene, Gsk, Gtk

from ..core.fingers import Finger, Hand
from ..core.handart import HandArt, load_hand_art
from ..core.i18n import _
from . import RESOURCE_PREFIX

HANDS_RESOURCE = f"{RESOURCE_PREFIX}/hands/hands.svg"
PULSE_MS = 320
CAPTION_GAP = 6


class FingerVisual(Enum):
    FREE = "free"
    ENROLLED = "enrolled"
    ACTIVE = "active"
    DISABLED = "disabled"


class HandsLayout(Enum):
    SIDE_BY_SIDE = "side-by-side"
    STACKED = "stacked"
    LEFT_ONLY = "left-only"
    RIGHT_ONLY = "right-only"


@lru_cache(maxsize=1)
def hand_art() -> HandArt:
    data = Gio.resources_lookup_data(HANDS_RESOURCE, Gio.ResourceLookupFlags.NONE)
    return load_hand_art(data.get_data())


@cache
def gsk_path(d: str) -> Gsk.Path:
    return Gsk.Path.parse(d)


def rgba(r: float, g: float, b: float, a: float = 1.0) -> Gdk.RGBA:
    color = Gdk.RGBA()
    color.red, color.green, color.blue, color.alpha = r, g, b, a
    return color


def with_alpha(color: Gdk.RGBA, alpha: float) -> Gdk.RGBA:
    return rgba(color.red, color.green, color.blue, alpha)


def mix(a: Gdk.RGBA, b: Gdk.RGBA, t: float) -> Gdk.RGBA:
    return rgba(
        a.red + (b.red - a.red) * t,
        a.green + (b.green - a.green) * t,
        a.blue + (b.blue - a.blue) * t,
    )


class Palette:
    """Colours derived from the current style (recomputed on every draw)."""

    def __init__(self, widget: Gtk.Widget):
        manager = Adw.StyleManager.get_default()
        dark = manager.get_dark()
        fg = widget.get_color()
        # Approximation of the Adwaita window background, used to make opaque fills.
        background = rgba(0.13, 0.13, 0.15) if dark else rgba(0.98, 0.98, 0.98)
        accent = manager.get_accent_color()
        self.accent = Adw.AccentColor.to_standalone_rgba(accent, dark)
        self.accent_bg = manager.get_accent_color_rgba()
        self.on_accent = rgba(1, 1, 1)
        self.fill = mix(background, fg, 0.10 if dark else 0.07)
        self.fill_hover = mix(background, fg, 0.16 if dark else 0.12)
        self.stroke = with_alpha(fg, 0.45)
        self.tip_enrolled = mix(self.fill, self.accent, 0.22)


class Geometry:
    """Maps artwork coordinates to widget coordinates for each visible hand."""

    def __init__(
        self, art: HandArt, layout: HandsLayout, width: float, height: float, caption: float = 0
    ):
        """``caption`` is the height kept free below each row of hands for its caption."""
        vx, vy, vw, vh = art.viewbox
        half = vw / 2
        left_src = (vx, vy, half, vh)
        right_src = (vx + half, vy, half, vh)
        self.transforms: dict[Hand, tuple[float, float, float]] = {}
        if layout is HandsLayout.SIDE_BY_SIDE:
            t = self._fit((vx, vy, vw, vh), (0, 0, width, height - caption))
            self.transforms = {Hand.LEFT: t, Hand.RIGHT: t}
        elif layout is HandsLayout.STACKED:
            row = height / 2
            self.transforms = {
                Hand.LEFT: self._fit(left_src, (0, 0, width, row - caption)),
                Hand.RIGHT: self._fit(right_src, (0, row, width, row - caption)),
            }
        elif layout is HandsLayout.LEFT_ONLY:
            self.transforms = {Hand.LEFT: self._fit(left_src, (0, 0, width, height - caption))}
        else:
            self.transforms = {Hand.RIGHT: self._fit(right_src, (0, 0, width, height - caption))}
        # Caption anchor of each hand: centred under its palm, below the drawing.
        self.captions: dict[Hand, tuple[float, float]] = {}
        for hand, (scale, ox, oy) in self.transforms.items():
            palm = gsk_path(art.palms[hand]).get_bounds()[1]
            centre = palm.get_x() + palm.get_width() / 2
            self.captions[hand] = (ox + centre * scale, oy + (vy + vh) * scale)

    @staticmethod
    def _fit(src, dst) -> tuple[float, float, float]:
        sx, sy, sw, sh = src
        dx, dy, dw, dh = dst
        scale = max(min(dw / sw, dh / sh), 0.01)
        ox = dx + (dw - sw * scale) / 2 - sx * scale
        oy = dy + (dh - sh * scale) / 2 - sy * scale
        return scale, ox, oy

    def get(self, hand: Hand):
        return self.transforms.get(hand)

    @staticmethod
    def aspect(art: HandArt, layout: HandsLayout) -> float:
        """Height / width of the drawing for a layout."""
        _, _, vw, vh = art.viewbox
        if layout is HandsLayout.SIDE_BY_SIDE:
            return vh / vw
        if layout is HandsLayout.STACKED:
            return 2 * vh / (vw / 2)
        return vh / (vw / 2)

    @staticmethod
    def rows(layout: HandsLayout) -> int:
        """Rows of hands (each row has its own caption strip)."""
        return 2 if layout is HandsLayout.STACKED else 1


def _apply(snapshot: Gtk.Snapshot, transform) -> None:
    scale, ox, oy = transform
    snapshot.translate(Graphene.Point().init(ox, oy))
    snapshot.scale(scale, scale)


def _check_path(cx: float, cy: float, r: float) -> Gsk.Path:
    return Gsk.Path.parse(
        f"M {cx - r * 0.45} {cy + r * 0.02} L {cx - r * 0.1} {cy + r * 0.38} "
        f"L {cx + r * 0.48} {cy - r * 0.32}"
    )


def _circle_path(cx: float, cy: float, r: float) -> Gsk.Path:
    builder = Gsk.PathBuilder.new()
    builder.add_circle(Graphene.Point().init(cx, cy), r)
    return builder.to_path()


class FingerButton(Gtk.Widget):
    """One finger: an accessible button whose shape is the finger in the artwork."""

    __gtype_name__ = "FingerprintsFingerButton"
    __gsignals__ = {"activated": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, finger: Finger, hands: "HandsView"):
        super().__init__(
            accessible_role=Gtk.AccessibleRole.BUTTON, focusable=True, focus_on_click=True
        )
        self.finger = finger
        self._hands = hands
        self._art = hand_art().fingers[finger]
        self._palm = hand_art().palms[finger.hand]
        self.visual = FingerVisual.FREE
        self.fraction = 0.0
        self._pulse = 0.0
        self._popovers: list[Gtk.Popover] = []
        self.add_css_class("finger")
        self.set_cursor_from_name("pointer")

        click = Gtk.GestureClick()
        click.connect("released", self._on_click)
        self.add_controller(click)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self.connect("state-flags-changed", lambda *_: self.queue_draw())

        self._animation = Adw.TimedAnimation(
            widget=self,
            value_from=0.0,
            value_to=1.0,
            duration=PULSE_MS,
            target=Adw.CallbackAnimationTarget.new(self._on_pulse_value),
        )
        self._animation.connect("done", lambda *_: self._on_pulse_value(0.0))
        self._update_accessibility()

    # ------------------------------------------------------------ state

    def set_visual(self, visual: FingerVisual, fraction: float = 0.0) -> None:
        self.visual = visual
        self.fraction = fraction
        self.set_sensitive(visual is not FingerVisual.DISABLED)
        self._update_accessibility()
        self.queue_draw()

    def pulse(self) -> None:
        """Short confirmation on the fingertip (instant when animations are disabled)."""
        self._animation.reset()
        self._animation.play()

    def _on_pulse_value(self, value: float) -> None:
        self._pulse = value
        self.queue_draw()

    def _update_accessibility(self) -> None:
        name = self.finger.label()
        label, description = {
            FingerVisual.FREE: (_("{finger}, no fingerprint"), _("Activate to enroll")),
            FingerVisual.ENROLLED: (_("{finger}, enrolled"), _("Activate to see options")),
            FingerVisual.ACTIVE: (_("{finger}, enrolling"), ""),
            FingerVisual.DISABLED: (_("{finger}, unavailable"), ""),
        }[self.visual]
        label = label.format(finger=name)
        self.update_property(
            [Gtk.AccessibleProperty.LABEL, Gtk.AccessibleProperty.DESCRIPTION],
            [label, description],
        )
        self.set_tooltip_text(label)

    # ------------------------------------------------------------ input

    def _on_click(self, gesture, _n_press, x, y) -> None:
        if self.contains(x, y):
            gesture.set_state(Gtk.EventSequenceState.CLAIMED)
            self.grab_focus()
            self.emit("activated")

    def _on_key(self, _controller, keyval, _keycode, _state) -> bool:
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space, Gdk.KEY_KP_Space):
            self.emit("activated")
            return True
        if keyval in (Gdk.KEY_Left, Gdk.KEY_Up):
            return self._hands.move_focus_from(self, -1)
        if keyval in (Gdk.KEY_Right, Gdk.KEY_Down):
            return self._hands.move_focus_from(self, 1)
        return False

    def _to_art(self, x: float, y: float):
        transform = self._hands.geometry.get(self.finger.hand) if self._hands.geometry else None
        if transform is None:
            return None
        scale, ox, oy = transform
        return Graphene.Point().init((x - ox) / scale, (y - oy) / scale)

    def do_contains(self, x: float, y: float) -> bool:
        point = self._to_art(x, y)
        if point is None:
            return False
        rule = Gsk.FillRule.WINDING
        return gsk_path(self._art.outline).in_fill(point, rule) and not gsk_path(
            self._palm
        ).in_fill(point, rule)

    def tip_rectangle(self) -> Gdk.Rectangle:
        """Where popovers should point to, in widget coordinates."""
        rect = Gdk.Rectangle()
        transform = self._hands.geometry.get(self.finger.hand) if self._hands.geometry else None
        ok, bounds = gsk_path(self._art.tip).get_bounds()
        if transform is None or not ok:
            rect.x, rect.y, rect.width, rect.height = 0, 0, 1, 1
            return rect
        scale, ox, oy = transform
        rect.x = int(ox + bounds.origin.x * scale)
        rect.y = int(oy + bounds.origin.y * scale)
        rect.width = max(1, int(bounds.size.width * scale))
        rect.height = max(1, int(bounds.size.height * scale))
        return rect

    # ------------------------------------------------------------ popovers

    def attach_popover(self, popover: Gtk.Popover) -> None:
        popover.set_parent(self)
        popover.set_pointing_to(self.tip_rectangle())
        self._popovers.append(popover)

        def on_closed(*_):
            if popover in self._popovers:
                self._popovers.remove(popover)
            popover.unparent()

        popover.connect("closed", lambda *_: GLibIdle.run(on_closed))

    def do_size_allocate(self, width: int, height: int, baseline: int) -> None:
        for popover in self._popovers:
            popover.present()

    def do_dispose(self) -> None:
        for popover in list(self._popovers):
            popover.unparent()
        self._popovers.clear()
        Gtk.Widget.do_dispose(self)

    # ------------------------------------------------------------ drawing

    def do_snapshot(self, snapshot: Gtk.Snapshot) -> None:
        transform = self._hands.geometry.get(self.finger.hand) if self._hands.geometry else None
        if transform is None:
            return
        scale = transform[0]
        colors = Palette(self)
        outline = gsk_path(self._art.outline)
        tip = gsk_path(self._art.tip)
        hover = bool(self.get_state_flags() & Gtk.StateFlags.PRELIGHT)
        active = self.visual is FingerVisual.ACTIVE
        enrolled = self.visual is FingerVisual.ENROLLED

        snapshot.save()
        _apply(snapshot, transform)
        rule = Gsk.FillRule.WINDING
        if self.visual is FingerVisual.DISABLED:
            snapshot.push_opacity(0.5)

        fill = colors.fill_hover if hover else colors.fill
        snapshot.append_fill(outline, rule, fill)

        # Fingertip: tinted when enrolled or enrolling; the print is drawn ridge by ridge.
        ridges = self._art.ridges
        visible = 0
        if enrolled:
            visible = len(ridges)
        elif active:
            visible = math.ceil(self.fraction * len(ridges) - 1e-9)
        if enrolled or active:
            snapshot.append_fill(tip, rule, colors.tip_enrolled)
        if visible:
            snapshot.push_fill(tip, rule)
            ridge_stroke = Gsk.Stroke.new(1.7)
            ridge_stroke.set_line_cap(Gsk.LineCap.ROUND)
            for d in ridges[:visible]:
                snapshot.append_stroke(gsk_path(d), ridge_stroke, colors.accent)
            snapshot.pop()
        if self._pulse > 0:
            flash = with_alpha(colors.accent, 0.45 * (1.0 - self._pulse))
            snapshot.append_fill(tip, rule, flash)

        outline_color = colors.accent if active else colors.stroke
        snapshot.append_stroke(outline, Gsk.Stroke.new(2.0 / scale), outline_color)

        if self.has_visible_focus():
            snapshot.append_stroke(outline, Gsk.Stroke.new(3.0 / scale), colors.accent)

        if enrolled:
            cx, cy = self._art.badge
            radius = 9.0
            snapshot.append_fill(_circle_path(cx, cy, radius), rule, colors.accent_bg)
            check = Gsk.Stroke.new(2.2)
            check.set_line_cap(Gsk.LineCap.ROUND)
            check.set_line_join(Gsk.LineJoin.ROUND)
            snapshot.append_stroke(_check_path(cx, cy, radius), check, colors.on_accent)

        if self.visual is FingerVisual.DISABLED:
            snapshot.pop()
        snapshot.restore()


class GLibIdle:
    @staticmethod
    def run(fn) -> None:
        from gi.repository import GLib

        def once():
            fn()
            return GLib.SOURCE_REMOVE

        GLib.idle_add(once)


class HandsView(Gtk.Widget):
    """Both hands. Emits ``finger-activated`` with the fprintd finger id."""

    __gtype_name__ = "HandsView"
    __gsignals__ = {"finger-activated": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.add_css_class("hands-view")
        self._layout = HandsLayout.SIDE_BY_SIDE
        self.geometry: Geometry | None = None
        self.buttons: dict[Finger, FingerButton] = {}
        for finger in Finger:
            button = FingerButton(finger, self)
            button.set_parent(self)
            button.connect("activated", self._on_finger_activated)
            self.buttons[finger] = button
        # Captions are drawn under each hand, so "left" and "right" never need guessing.
        self.captions: dict[Hand, Gtk.Label] = {}
        for hand, text in ((Hand.LEFT, _("Left Hand")), (Hand.RIGHT, _("Right Hand"))):
            caption = Gtk.Label(label=text, css_classes=["hand-caption"])
            caption.set_parent(self)
            self.captions[hand] = caption
        manager = Adw.StyleManager.get_default()
        self._style_handlers = [
            manager.connect("notify::dark", self._on_style_changed),
            manager.connect("notify::accent-color", self._on_style_changed),
        ]
        self.update_property([Gtk.AccessibleProperty.LABEL], [_("Hands: choose a finger")])

    # ------------------------------------------------------------ API

    @GObject.Property(type=str, default=HandsLayout.SIDE_BY_SIDE.value)
    def layout(self) -> str:
        return self._layout.value

    @layout.setter
    def layout(self, value: str) -> None:
        self.set_layout(HandsLayout(value))

    def set_layout(self, layout: HandsLayout) -> None:
        if layout is not self._layout:
            self._layout = layout
            self.queue_resize()

    def set_states(self, enrolled: set[Finger] | frozenset[Finger], *, disabled: bool = False):
        for finger, button in self.buttons.items():
            if disabled:
                button.set_visual(FingerVisual.DISABLED)
            elif finger in enrolled:
                button.set_visual(FingerVisual.ENROLLED)
            else:
                button.set_visual(FingerVisual.FREE)

    def set_interactive(self, interactive: bool) -> None:
        """Display-only mode (enroll page): fingers neither react nor take focus."""
        self.set_can_target(interactive)
        for button in self.buttons.values():
            button.set_focusable(interactive)
            button.set_cursor_from_name("pointer" if interactive else None)

    def set_active(self, finger: Finger, fraction: float) -> None:
        self.buttons[finger].set_visual(FingerVisual.ACTIVE, fraction)

    def pulse(self, finger: Finger) -> None:
        self.buttons[finger].pulse()

    def move_focus_from(self, button: FingerButton, step: int) -> bool:
        order = [b for f, b in self.buttons.items() if b.get_child_visible() and b.get_sensitive()]
        if button not in order:
            return False
        target = order[(order.index(button) + step) % len(order)]
        return target.grab_focus()

    def _on_finger_activated(self, button: FingerButton) -> None:
        self.emit("finger-activated", button.finger.id)

    def _on_style_changed(self, *_args) -> None:
        self.queue_draw()
        for button in self.buttons.values():
            button.queue_draw()

    # ------------------------------------------------------------ GTK

    def do_get_request_mode(self) -> Gtk.SizeRequestMode:
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def _caption_height(self) -> int:
        """Height of one caption strip: the tallest caption plus the gap above it."""
        tallest = max(c.measure(Gtk.Orientation.VERTICAL, -1)[1] for c in self.captions.values())
        return tallest + CAPTION_GAP

    def do_measure(self, orientation: Gtk.Orientation, for_size: int):
        aspect = Geometry.aspect(hand_art(), self._layout)
        if orientation == Gtk.Orientation.HORIZONTAL:
            minimum = 160 if self._layout is HandsLayout.STACKED else 280
            return minimum, 720, -1, -1
        width = for_size if for_size > 0 else 720
        captions = self._caption_height() * Geometry.rows(self._layout)
        height = int(width * aspect) + captions
        return min(height, 160 + captions), height, -1, -1

    def do_size_allocate(self, width: int, height: int, baseline: int) -> None:
        caption_height = self._caption_height()
        self.geometry = Geometry(hand_art(), self._layout, width, height, caption_height)
        for finger, button in self.buttons.items():
            button.set_child_visible(self.geometry.get(finger.hand) is not None)
            button.allocate(width, height, baseline, None)
        for hand, caption in self.captions.items():
            anchor = self.geometry.captions.get(hand)
            caption.set_child_visible(anchor is not None)
            if anchor is None:
                continue
            x, y = anchor
            cap_width = min(caption.measure(Gtk.Orientation.HORIZONTAL, -1)[1], width)
            left = max(0, min(round(x - cap_width / 2), width - cap_width))
            box = Gdk.Rectangle()
            box.x, box.y = left, round(y + CAPTION_GAP)
            box.width, box.height = cap_width, caption_height - CAPTION_GAP
            caption.size_allocate(box, -1)

    def do_snapshot(self, snapshot: Gtk.Snapshot) -> None:
        if self.geometry is None:
            return
        for button in self.buttons.values():
            self.snapshot_child(button, snapshot)
        # Palms on top of the finger bases, so fingers look attached.
        colors = Palette(self)
        art = hand_art()
        for hand, d in art.palms.items():
            transform = self.geometry.get(hand)
            if transform is None:
                continue
            snapshot.save()
            _apply(snapshot, transform)
            path = gsk_path(d)
            snapshot.append_fill(path, Gsk.FillRule.WINDING, colors.fill)
            snapshot.append_stroke(path, Gsk.Stroke.new(2.1 / transform[0]), colors.stroke)
            snapshot.restore()
        for caption in self.captions.values():
            self.snapshot_child(caption, snapshot)

    def do_dispose(self) -> None:
        manager = Adw.StyleManager.get_default()
        for handler in self._style_handlers:
            manager.disconnect(handler)
        self._style_handlers = []
        for button in self.buttons.values():
            button.unparent()
        self.buttons = {}
        for caption in self.captions.values():
            caption.unparent()
        self.captions = {}
        Gtk.Widget.do_dispose(self)
