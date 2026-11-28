# SPDX-License-Identifier: GPL-3.0-or-later
"""List alternative to the hands drawing (FR-008): same states and actions."""

from gi.repository import Adw, Gio, GLib, GObject, Gtk

from ..core.fingers import Finger, Hand
from ..core.i18n import _
from . import RESOURCE_PREFIX


def finger_menu(finger: Finger) -> Gio.Menu:
    menu = Gio.Menu()
    for label, action in (
        (_("_Test"), "win.test-finger"),
        (_("_Enroll Again…"), "win.reenroll-finger"),
        (_("_Delete…"), "win.delete-finger"),
    ):
        item = Gio.MenuItem.new(label, None)
        item.set_action_and_target_value(action, GLib.Variant("s", finger.id))
        menu.append_item(item)
    return menu


@Gtk.Template(resource_path=f"{RESOURCE_PREFIX}/ui/fingers-list.ui")
class FingersList(Adw.Bin):
    """Emits ``finger-activated`` for fingers without a fingerprint."""

    __gtype_name__ = "FingersList"
    __gsignals__ = {"finger-activated": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    left_group = Gtk.Template.Child()
    right_group = Gtk.Template.Child()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._rows: list[Adw.ActionRow] = []

    def set_states(self, enrolled, *, disabled: bool = False) -> None:
        for group in (self.left_group, self.right_group):
            for row in list(self._rows):
                if row.get_ancestor(Adw.PreferencesGroup) is group:
                    group.remove(row)
        self._rows = []
        for finger in Finger:
            group = self.left_group if finger.hand is Hand.LEFT else self.right_group
            row = Adw.ActionRow(title=finger.label())
            row.set_sensitive(not disabled)
            if finger in enrolled:
                row.set_subtitle(_("Enrolled"))
                icon = Gtk.Image.new_from_icon_name("object-select-symbolic")
                icon.add_css_class("accent")
                icon.update_property([Gtk.AccessibleProperty.LABEL], [_("Enrolled")])
                row.add_prefix(icon)
                menu = Gtk.MenuButton(
                    icon_name="view-more-symbolic",
                    menu_model=finger_menu(finger),
                    valign=Gtk.Align.CENTER,
                    tooltip_text=_("Options for {finger}").format(finger=finger.label()),
                )
                menu.add_css_class("flat")
                row.add_suffix(menu)
                row.set_activatable_widget(menu)
            else:
                row.set_subtitle(_("No fingerprint"))
                button = Gtk.Button(
                    label=_("_Enroll"),
                    use_underline=True,
                    valign=Gtk.Align.CENTER,
                )
                button.add_css_class("flat")
                button.connect("clicked", lambda _b, f=finger: self.emit("finger-activated", f.id))
                row.add_suffix(button)
                row.set_activatable_widget(button)
            group.add(row)
            self._rows.append(row)
