# SPDX-License-Identifier: GPL-3.0-or-later
"""Helpers shared by the enroll and test pages to draw a FlowView."""

from gi.repository import Gtk

from ..core.flows import FlowAction, FlowPhase, FlowView, Tone
from ..core.i18n import _

TONE_CLASSES = {
    Tone.NEUTRAL: None,
    Tone.POSITIVE: "positive",
    Tone.WARNING: "warning",
    Tone.ERROR: "error",
}


def action_label(action: FlowAction) -> str:
    return {
        FlowAction.CANCEL: _("_Cancel"),
        FlowAction.RETRY: _("_Try Again"),
        FlowAction.TEST_NOW: _("_Test Now"),
        FlowAction.CHOOSE_ANOTHER: _("C_hoose Another Finger"),
        FlowAction.BACK: _("_Back"),
        FlowAction.DONE: _("_Done"),
    }[action]


def set_tone(widget: Gtk.Widget, tone: Tone) -> None:
    for css in TONE_CLASSES.values():
        if css:
            widget.remove_css_class(css)
    css = TONE_CLASSES[tone]
    if css:
        widget.add_css_class(css)


def fill_actions(box: Gtk.Box, view: FlowView, on_action) -> Gtk.Button | None:
    """Rebuild the action buttons (except Cancel, which lives in the header).

    Returns the suggested (first) button so the page can focus it.
    """
    child = box.get_first_child()
    while child is not None:
        box.remove(child)
        child = box.get_first_child()
    first = None
    for action in view.actions:
        if action is FlowAction.CANCEL:
            continue
        button = Gtk.Button(label=action_label(action), use_underline=True)
        button.add_css_class("pill")
        if first is None:
            button.add_css_class("suggested-action")
            first = button
        button.connect("clicked", lambda _b, a=action: on_action(a))
        box.append(button)
    box.set_visible(first is not None)
    return first


def progress_text(view: FlowView) -> str:
    if view.phase is FlowPhase.PREPARING:
        return ""
    if view.total:
        return _("{progress} of {total}").format(progress=view.progress, total=view.total)
    return str(view.progress) if view.progress else ""
