# SPDX-License-Identifier: GPL-3.0-or-later
"""Confirmation dialogs (contracts/ui-screens.md)."""

from collections.abc import Callable, Iterable

from gi.repository import Adw, Gtk

from ..core.fingers import Finger
from ..core.i18n import _


def _confirm(
    parent: Gtk.Widget,
    heading: str,
    body: str,
    confirm_label: str,
    on_yes: Callable[[], None],
    *,
    destructive: bool,
) -> Adw.AlertDialog:
    dialog = Adw.AlertDialog(heading=heading, body=body)
    dialog.add_response("cancel", _("_Cancel"))
    dialog.add_response("confirm", confirm_label)
    dialog.set_response_appearance(
        "confirm",
        Adw.ResponseAppearance.DESTRUCTIVE if destructive else Adw.ResponseAppearance.SUGGESTED,
    )
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")

    def on_response(_dialog, response):
        if response == "confirm":
            on_yes()

    dialog.connect("response", on_response)
    dialog.present(parent)
    return dialog


def confirm_reenroll(parent, finger: Finger, on_yes) -> Adw.AlertDialog:
    return _confirm(
        parent,
        _("Enroll {finger} Again?").format(finger=finger.label()),
        _("The current fingerprint will be deleted before the new enrollment starts."),
        _("_Enroll Again"),
        on_yes,
        destructive=True,
    )


def confirm_delete(parent, finger: Finger, on_yes) -> Adw.AlertDialog:
    return _confirm(
        parent,
        _("Delete the {finger} Fingerprint?").format(finger=finger.label()),
        _("You will no longer be able to use this finger until you enroll it again."),
        _("_Delete"),
        on_yes,
        destructive=True,
    )


def confirm_delete_all(parent, fingers: Iterable[Finger], on_yes) -> Adw.AlertDialog:
    names = ", ".join(f.label() for f in Finger if f in set(fingers))
    return _confirm(
        parent,
        _("Delete All Fingerprints?"),
        _("These fingerprints will be deleted: {fingers}.").format(fingers=names),
        _("_Delete All"),
        on_yes,
        destructive=True,
    )
