# SPDX-License-Identifier: GPL-3.0-or-later
"""Application entry point."""

import contextlib
import gettext
import locale
import sys

from gi.repository import Adw, Gdk, Gio, Gtk

from ..core import i18n
from ..core.i18n import DOMAIN, _
from . import APPLICATION_ID, RESOURCE_PREFIX


class FingerprintsApplication(Adw.Application):
    def __init__(self, version: str):
        super().__init__(application_id=APPLICATION_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.version = version
        self._add_action("quit", lambda *_: self.quit_safely(), ["<Control>q"])
        self._add_action("about", self._on_about)
        self.set_accels_for_action("win.toggle-view", ["<Control>l"])

    def _add_action(self, name, callback, accels=None):
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        if accels:
            self.set_accels_for_action(f"app.{name}", accels)

    def do_startup(self):
        Adw.Application.do_startup(self)
        # Windows and dialogs use the installed app icon (X11 has no other way to find it).
        Gtk.Window.set_default_icon_name(APPLICATION_ID)
        css = Gtk.CssProvider()
        css.load_from_resource(f"{RESOURCE_PREFIX}/style.css")
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def do_activate(self):
        from .window import FingerprintsWindow

        window = self.props.active_window or FingerprintsWindow(application=self)
        window.present()

    def quit_safely(self):
        window = self.props.active_window
        if window is not None:
            window.close()
        else:
            self.quit()

    def _on_about(self, *_args):
        about = Adw.AboutDialog(
            application_name=_("Fingerprints"),
            application_icon=APPLICATION_ID,
            version=self.version,
            developer_name="Scheffer Consulting Technology",
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/SchefferConsultingTechnology/Fingerprints",
            issue_url="https://github.com/SchefferConsultingTechnology/Fingerprints/issues",
            comments=_("Set up fingerprint login"),
            translator_credits=_("translator-credits"),
        )
        about.present(self.props.active_window)


def setup_translations(localedir: str) -> None:
    with contextlib.suppress(locale.Error):
        locale.setlocale(locale.LC_ALL, "")
    locale.bindtextdomain(DOMAIN, localedir)
    locale.textdomain(DOMAIN)
    gettext.bindtextdomain(DOMAIN, localedir)
    gettext.textdomain(DOMAIN)
    i18n.setup(localedir)


def main(version: str, localedir: str) -> int:
    setup_translations(localedir)
    app = FingerprintsApplication(version)
    return app.run(sys.argv)
