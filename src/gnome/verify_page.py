# SPDX-License-Identifier: GPL-3.0-or-later
"""Fingerprint test page."""

from gi.repository import Adw, GObject, Gtk

from ..core.fingers import Finger
from ..core.flows import FlowAction, FlowPhase, FlowView, VerifyFlow
from ..core.i18n import _
from ..core.service import ReaderService
from . import RESOURCE_PREFIX
from .flow_widgets import fill_actions, set_tone

ICONS = {
    FlowPhase.SUCCEEDED: "object-select-symbolic",
    FlowPhase.FAILED: "dialog-warning-symbolic",
}


@Gtk.Template(resource_path=f"{RESOURCE_PREFIX}/ui/verify-page.ui")
class VerifyPage(Adw.NavigationPage):
    __gtype_name__ = "VerifyPage"
    __gsignals__ = {"finished": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    cancel_button = Gtk.Template.Child()
    status_icon = Gtk.Template.Child()
    instruction_label = Gtk.Template.Child()
    spinner = Gtk.Template.Child()
    actions_box = Gtk.Template.Child()

    def __init__(self, service: ReaderService, finger: Finger | None):
        super().__init__()
        self.finger = finger
        if finger is None:
            self.set_title(_("Test Fingerprint"))
        else:
            self.set_title(_("Test {finger}").format(finger=finger.label()))
        self.cancel_button.connect("clicked", lambda *_: self.flow.cancel())
        shortcut = Gtk.ShortcutController()
        shortcut.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("Escape"),
                Gtk.CallbackAction.new(lambda *_: self._on_escape()),
            )
        )
        self.add_controller(shortcut)
        self.flow = VerifyFlow(service, finger, self._on_view)
        self.flow.start()

    def cancel(self) -> None:
        self.flow.cancel()

    def _on_escape(self) -> bool:
        if self.flow.view.phase.final:
            self.emit("finished", FlowAction.BACK.value)
        else:
            self.cancel()
        return True

    def _on_action(self, action: FlowAction) -> None:
        if action is FlowAction.RETRY:
            self.flow.start()
        else:
            self.emit("finished", action.value)

    def _on_view(self, view: FlowView) -> None:
        if view.phase is FlowPhase.CANCELLED:
            self.emit("finished", FlowAction.BACK.value)
            return
        final = view.phase.final
        self.set_can_pop(final)
        self.cancel_button.set_visible(not final)
        self.spinner.set_visible(view.phase is FlowPhase.PREPARING)
        self.status_icon.set_from_icon_name(ICONS.get(view.phase, "auth-fingerprint-symbolic"))
        self.instruction_label.set_label(view.instruction)
        set_tone(self.instruction_label, view.tone)
        set_tone(self.status_icon, view.tone)
        suggested = fill_actions(self.actions_box, view, self._on_action)
        if suggested is not None:
            suggested.grab_focus()
        priority = (
            Gtk.AccessibleAnnouncementPriority.HIGH
            if final
            else Gtk.AccessibleAnnouncementPriority.MEDIUM
        )
        self.announce(view.instruction, priority)
