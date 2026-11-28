# SPDX-License-Identifier: GPL-3.0-or-later
"""Guided enrollment page: progress on the fingertip, one instruction at a time."""

from gi.repository import Adw, GObject, Gtk

from ..core.fingers import Finger, Hand
from ..core.flows import EnrollFlow, FlowAction, FlowPhase, FlowView
from ..core.service import ReaderService
from . import RESOURCE_PREFIX
from .flow_widgets import fill_actions, progress_text, set_tone
from .hands_view import HandsLayout, HandsView  # noqa: F401 (registers $HandsView)


@Gtk.Template(resource_path=f"{RESOURCE_PREFIX}/ui/enroll-page.ui")
class EnrollPage(Adw.NavigationPage):
    __gtype_name__ = "EnrollPage"
    __gsignals__ = {"finished": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    cancel_button = Gtk.Template.Child()
    hands_view = Gtk.Template.Child()
    progress_label = Gtk.Template.Child()
    progress_bar = Gtk.Template.Child()
    spinner = Gtk.Template.Child()
    instruction_label = Gtk.Template.Child()
    actions_box = Gtk.Template.Child()

    def __init__(
        self,
        service: ReaderService,
        finger: Finger,
        enrolled: frozenset[Finger],
        *,
        replace: bool = False,
    ):
        super().__init__()
        self.finger = finger
        self._enrolled = frozenset(enrolled) - {finger}
        from ..core.i18n import _

        self.set_title(_("Enroll {finger}").format(finger=finger.label()))
        layout = HandsLayout.LEFT_ONLY if finger.hand is Hand.LEFT else HandsLayout.RIGHT_ONLY
        self.hands_view.set_layout(layout)
        self.hands_view.set_interactive(False)
        self.hands_view.set_states(self._enrolled)
        self.hands_view.set_active(finger, 0.0)

        self.cancel_button.connect("clicked", lambda *_: self.cancel())
        shortcut = Gtk.ShortcutController()
        shortcut.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("Escape"),
                Gtk.CallbackAction.new(lambda *_: self._on_escape()),
            )
        )
        self.add_controller(shortcut)

        self.flow = EnrollFlow(service, finger, self._on_view, replace=replace)
        self.flow.start()

    # ------------------------------------------------------------ actions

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
            self.hands_view.set_active(self.finger, 0.0)
            self.flow.start()
        else:
            self.emit("finished", action.value)

    # ------------------------------------------------------------ drawing

    def _on_view(self, view: FlowView) -> None:
        if view.phase is FlowPhase.CANCELLED:
            self.emit("finished", FlowAction.BACK.value)
            return
        final = view.phase.final
        self.set_can_pop(final)
        self.cancel_button.set_visible(not final)
        self.spinner.set_visible(view.phase is FlowPhase.PREPARING)

        text = progress_text(view)
        self.progress_label.set_label(text)
        self.progress_label.set_visible(bool(text) and view.phase is not FlowPhase.FAILED)
        self.progress_bar.set_fraction(view.fraction)
        self.progress_bar.set_visible(view.total is not None and view.phase is not FlowPhase.FAILED)

        self.instruction_label.set_label(view.instruction)
        set_tone(self.instruction_label, view.tone)

        if view.phase is FlowPhase.SUCCEEDED:
            self.hands_view.set_states(self._enrolled | {self.finger})
        elif view.phase is FlowPhase.FAILED:
            self.hands_view.set_states(self._enrolled)
        else:
            self.hands_view.set_active(self.finger, view.fraction)
        if view.pulse:
            self.hands_view.pulse(self.finger)

        suggested = fill_actions(self.actions_box, view, self._on_action)
        if suggested is not None:
            suggested.grab_focus()

        announcement = f"{text}. {view.instruction}" if text else view.instruction
        priority = (
            Gtk.AccessibleAnnouncementPriority.HIGH
            if final
            else Gtk.AccessibleAnnouncementPriority.MEDIUM
        )
        self.announce(announcement, priority)
