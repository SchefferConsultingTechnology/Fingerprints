#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Take the store screenshots with the simulated reader, in English and Brazilian Portuguese.

Writes data/screenshots/<lang>/{hands,enroll-done,list}.png (760 x 680, light theme), used by the
AppStream metadata and the README (specs/003-packaging-flatpak/research.md R12).

Needs a build (meson compile -C _build) and a display; a headless Broadway one is enough:

    gtk4-broadwayd :7 &
    GDK_BACKEND=broadway BROADWAY_DISPLAY=:7 tools/take-screenshots.py
"""

import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Graphene, Gtk  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESOURCE = ROOT / "_build" / "data" / "fingerprints.gresource"
LOCALEDIR = ROOT / "_build" / "po"
OUT = ROOT / "data" / "screenshots"
SIZE = (760, 680)
LANGUAGES = ("en", "pt_BR")


def load_package() -> None:
    spec = importlib.util.spec_from_file_location(
        "fingerprints", ROOT / "src" / "__init__.py", submodule_search_locations=[str(ROOT / "src")]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["fingerprints"] = module
    spec.loader.exec_module(module)


def iterate(seconds: float, window: Gtk.Window | None = None) -> None:
    """Run the main loop for a while, asking for frames (headless backends need it)."""
    context = GLib.MainContext.default()
    clock = window.get_frame_clock() if window else None
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if clock:
            clock.request_phase(Gdk.FrameClockPhase.LAYOUT | Gdk.FrameClockPhase.PAINT)
        context.iteration(False)
        time.sleep(0.005)


def wait_for(predicate, timeout: float = 5.0) -> None:
    context = GLib.MainContext.default()
    end = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > end:
            raise TimeoutError("the window did not reach the expected state")
        context.iteration(False)


def save(window: Gtk.Window, path: Path) -> None:
    iterate(0.8, window)
    width, height = window.get_width(), window.get_height()
    paintable = Gtk.WidgetPaintable(widget=window)
    for _ in range(200):
        snapshot = Gtk.Snapshot()
        paintable.snapshot(snapshot, width, height)
        node = snapshot.to_node()
        if node is not None:
            break
        iterate(0.05, window)
    else:
        raise RuntimeError("the window was never painted")
    bounds = Graphene.Rect().init(0, 0, width, height)
    path.parent.mkdir(parents=True, exist_ok=True)
    window.get_renderer().render_texture(node, bounds).save_to_png(str(path))
    print(path.relative_to(ROOT))


def take(app, lang: str) -> None:
    from fingerprints.core.fake import FakeBackend
    from fingerprints.core.fingers import Finger
    from fingerprints.core.flows import FlowPhase
    from fingerprints.core.service import ReaderService
    from fingerprints.gnome.window import FingerprintsWindow

    def window_with(**fake_kwargs) -> FingerprintsWindow:
        fake = FakeBackend(name="Synaptics Sensors", **fake_kwargs)
        window = FingerprintsWindow(
            application=app, service=ReaderService(fake, inactivity_timeout=0)
        )
        window.set_default_size(*SIZE)
        window.main_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        window.hands_mode_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        window.present()
        wait_for(lambda: window.main_stack.get_visible_child_name() == "hands")
        return window

    enrolled = {"left-thumb", "right-index-finger"}

    window = window_with(enrolled=enrolled)
    save(window, OUT / lang / "hands.png")
    window.view_toggle.set_active_name("list")
    save(window, OUT / lang / "list.png")
    window.destroy()

    window = window_with(enrolled=enrolled)
    window.start_enroll(Finger.LEFT_INDEX_FINGER)
    page = window.navigation.get_visible_page()
    wait_for(lambda: page.flow.view.phase is FlowPhase.SUCCEEDED, timeout=10)
    save(window, OUT / lang / "enroll-done.png")
    window.destroy()


def main() -> int:
    if not RESOURCE.exists():
        print("Build first: meson compile -C _build", file=sys.stderr)
        return 1
    if len(sys.argv) < 3 or sys.argv[1] != "--lang":
        # GTK reads the language once, so each language runs in its own process.
        for lang in LANGUAGES:
            env = dict(os.environ, LANGUAGE=lang)
            if subprocess.run([sys.executable, __file__, "--lang", lang], env=env).returncode:
                return 1
        return 0
    lang = sys.argv[2]
    load_package()
    Gio.Resource.load(str(RESOURCE))._register()
    from fingerprints.gnome.main import setup_translations

    setup_translations(str(LOCALEDIR))
    if not Gtk.init_check():
        print("No display (see the usage at the top of this file)", file=sys.stderr)
        return 1
    Adw.init()
    Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)

    from fingerprints.gnome.main import FingerprintsApplication

    app = FingerprintsApplication("screenshots")
    app.register(None)
    take(app, lang)
    return 0


if __name__ == "__main__":
    sys.exit(main())
