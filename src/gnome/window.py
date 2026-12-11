# SPDX-License-Identifier: GPL-3.0-or-later
"""Main window: reader state, the hands, and navigation to enroll/test pages."""

import time

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from ..core import create_service
from ..core.distro import current_install_guidance
from ..core.fingers import Finger
from ..core.flows import FlowAction
from ..core.i18n import _
from ..core.models import ReaderState, ReaderStatus
from . import RESOURCE_PREFIX
from .dialogs import confirm_delete, confirm_delete_all, confirm_reenroll
from .enroll_page import EnrollPage
from .fingers_list import FingersList, finger_menu  # noqa: F401 (registers $FingersList)
from .hands_view import HandsView  # noqa: F401 (registers $HandsView)
from .verify_page import VerifyPage

CLOSE_GRACE_SECONDS = 5.0

STACK_FOR_STATE = {
    ReaderState.AVAILABLE: "hands",
    ReaderState.NO_READER: "no-reader",
    ReaderState.SERVICE_MISSING: "no-service",
    ReaderState.ERROR: "error",
}


@Gtk.Template(resource_path=f"{RESOURCE_PREFIX}/ui/window.ui")
class FingerprintsWindow(Adw.ApplicationWindow):
    __gtype_name__ = "FingerprintsWindow"

    toast_overlay = Gtk.Template.Child()
    navigation = Gtk.Template.Child()
    main_page = Gtk.Template.Child()
    view_toggle = Gtk.Template.Child()
    window_title = Gtk.Template.Child()
    main_stack = Gtk.Template.Child()
    no_service_page = Gtk.Template.Child()
    no_reader_page = Gtk.Template.Child()
    error_page = Gtk.Template.Child()
    install_note = Gtk.Template.Child()
    install_box = Gtk.Template.Child()
    install_entry = Gtk.Template.Child()
    hands_mode_stack = Gtk.Template.Child()
    hands_view = Gtk.Template.Child()
    fingers_list = Gtk.Template.Child()

    def __init__(self, service=None, **kwargs):
        super().__init__(**kwargs)
        self.service = service or create_service()
        self.status: ReaderStatus | None = None
        self._closing = False

        self._add_action("rescan", lambda *_: self.refresh())
        self._add_action("copy-install", lambda *_: self._copy_install_command())
        self._add_action("delete-all", lambda *_: self._ask_delete_all())
        self._add_action("toggle-view", lambda *_: self._toggle_view())
        self._add_action("test-finger", self._on_test_finger, "s")
        self._add_action("reenroll-finger", self._on_reenroll_finger, "s")
        self._add_action("delete-finger", self._on_delete_finger, "s")

        self.hands_view.connect("finger-activated", self._on_finger_activated)
        self.fingers_list.connect("finger-activated", self._on_finger_activated)
        self.view_toggle.connect("notify::active-name", self._on_view_toggle)
        self.connect("close-request", self._on_close_request)
        self.refresh()

    def _add_action(self, name, callback, parameter_type: str | None = None):
        variant_type = GLib.VariantType.new(parameter_type) if parameter_type else None
        action = Gio.SimpleAction.new(name, variant_type)
        action.connect("activate", callback)
        self.add_action(action)

    def _enable(self, name: str, enabled: bool) -> None:
        self.lookup_action(name).set_enabled(enabled)

    # ------------------------------------------------------------ status

    def refresh(self) -> None:
        if self.status is None or self.status.state is not ReaderState.AVAILABLE:
            self.main_stack.set_visible_child_name("loading")
        self.service.get_status(self._on_status)

    def _on_status(self, status: ReaderStatus) -> None:
        self.status = status
        self.main_stack.set_visible_child_name(STACK_FOR_STATE[status.state])
        available = status.state is ReaderState.AVAILABLE
        self.view_toggle.set_visible(available)
        self._enable("delete-all", available and bool(status.enrolled))
        if available:
            self.window_title.set_subtitle(status.info.name if status.info else "")
            self.hands_view.set_states(status.enrolled)
            self.fingers_list.set_states(status.enrolled)
        else:
            self.window_title.set_subtitle("")
            page = {
                ReaderState.NO_READER: self.no_reader_page,
                ReaderState.SERVICE_MISSING: self.no_service_page,
            }.get(status.state, self.error_page)
            page.set_description(status.message)
            if status.state is ReaderState.SERVICE_MISSING:
                self._show_install_guidance()

    def _show_install_guidance(self) -> None:
        """The fprintd install command for this system's distribution (core/distro.py)."""
        guidance = current_install_guidance()
        self.install_note.set_label(guidance.note)
        has_command = guidance.command is not None
        self.install_entry.set_text(guidance.command or "")
        self.install_box.set_visible(has_command)
        self._enable("copy-install", has_command)

    @property
    def enrolled(self) -> frozenset[Finger]:
        return self.status.enrolled if self.status else frozenset()

    def toast(self, text: str) -> None:
        self.toast_overlay.add_toast(Adw.Toast(title=text, timeout=4))

    # ------------------------------------------------------------ main page

    def _copy_install_command(self) -> None:
        if not self.install_entry.get_text():
            return
        Gdk.Display.get_default().get_clipboard().set(self.install_entry.get_text())
        self.toast(_("Command copied"))

    def _toggle_view(self) -> None:
        current = self.view_toggle.get_active_name()
        self.view_toggle.set_active_name("list" if current == "hands" else "hands")

    def _on_view_toggle(self, *_args) -> None:
        self.hands_mode_stack.set_visible_child_name(self.view_toggle.get_active_name() or "hands")

    def _on_finger_activated(self, _widget, finger_id: str) -> None:
        finger = Finger.from_id(finger_id)
        if finger in self.enrolled:
            popover = Gtk.PopoverMenu.new_from_model(finger_menu(finger))
            self.hands_view.buttons[finger].attach_popover(popover)
            popover.popup()
        else:
            self.start_enroll(finger)

    # ------------------------------------------------------------ flows

    def start_enroll(self, finger: Finger, *, replace: bool = False) -> None:
        page = EnrollPage(self.service, finger, self.enrolled, replace=replace)
        page.connect("finished", self._on_page_finished)
        self.navigation.push(page)

    def start_verify(self, finger: Finger | None, *, replace_current: bool = False) -> None:
        page = VerifyPage(self.service, finger)
        page.connect("finished", self._on_page_finished)
        if replace_current:
            self.navigation.replace([self.main_page, page])
        else:
            self.navigation.push(page)

    def _on_page_finished(self, page, action_name: str) -> None:
        action = FlowAction(action_name)
        if action is FlowAction.TEST_NOW and isinstance(page, EnrollPage):
            self.start_verify(page.finger, replace_current=True)
            return
        self.navigation.pop_to_tag("main")
        self.refresh()

    def _finger_from_param(self, parameter: GLib.Variant) -> Finger:
        return Finger.from_id(parameter.get_string())

    def _on_test_finger(self, _action, parameter) -> None:
        self.start_verify(self._finger_from_param(parameter))

    def _on_reenroll_finger(self, _action, parameter) -> None:
        finger = self._finger_from_param(parameter)
        confirm_reenroll(self, finger, lambda: self.start_enroll(finger, replace=True))

    def _on_delete_finger(self, _action, parameter) -> None:
        finger = self._finger_from_param(parameter)
        confirm_delete(self, finger, lambda: self._run_delete(finger))

    def _ask_delete_all(self) -> None:
        if self.enrolled:
            confirm_delete_all(self, self.enrolled, lambda: self._run_delete(None))

    def _run_delete(self, finger: Finger | None) -> None:
        self.hands_view.set_states(self.enrolled, disabled=True)
        self.fingers_list.set_states(self.enrolled, disabled=True)

        def on_event(event) -> None:
            if event.final:
                self.toast(event.message)
                self.refresh()

        if finger is None:
            self.service.delete_all(on_event)
        else:
            self.service.delete(finger, on_event)

    # ------------------------------------------------------------ closing

    def _on_close_request(self, _window) -> bool:
        if self._closing:
            return False
        if not self.service.busy:
            self.service.close()
            return False
        # Cancel the running operation and wait until the reader is released (research R10).
        self._closing = True
        self.set_visible(False)
        app = self.get_application()
        app.hold()
        self.service.close()
        deadline = time.monotonic() + CLOSE_GRACE_SECONDS

        def wait_release() -> bool:
            if self.service.busy and time.monotonic() < deadline:
                return GLib.SOURCE_CONTINUE
            app.release()
            self.destroy()
            return GLib.SOURCE_REMOVE

        GLib.timeout_add(50, wait_release)
        return True
