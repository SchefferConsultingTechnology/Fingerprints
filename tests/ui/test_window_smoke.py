# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke test of the GNOME window with the simulated reader.

Opt-in, so running pytest never opens windows on the desktop:

    gtk4-broadwayd :9 &
    GDK_BACKEND=broadway BROADWAY_DISPLAY=:9 FINGERPRINTS_UI_TESTS=1 python3 -m pytest tests/ui

Requires a build (`meson compile -C _build`) for the compiled UI resource.
"""

import os
from pathlib import Path

import pytest

from conftest import run_until

ROOT = Path(__file__).resolve().parents[2]
RESOURCE = ROOT / "_build" / "data" / "fingerprints.gresource"

pytestmark = pytest.mark.skipif(
    os.environ.get("FINGERPRINTS_UI_TESTS") != "1" or not RESOURCE.exists(),
    reason="UI smoke test is opt-in (FINGERPRINTS_UI_TESTS=1) and needs _build",
)


@pytest.fixture(scope="module")
def app():
    from gi.repository import Gio, Gtk

    import fingerprints.gnome  # noqa: F401  (gi.require_version)

    if not Gtk.init_check():
        pytest.skip("no display")
    Gio.Resource.load(str(RESOURCE))._register()
    from fingerprints.gnome.main import FingerprintsApplication

    application = FingerprintsApplication("test")
    application.register(None)
    return application


def make_window(app, **fake_kwargs):
    from fingerprints.core.fake import FakeBackend
    from fingerprints.core.service import ReaderService
    from fingerprints.gnome.window import FingerprintsWindow

    fake = FakeBackend(**fake_kwargs)
    window = FingerprintsWindow(application=app, service=ReaderService(fake, inactivity_timeout=0))
    window.present()
    return window, fake


def test_main_page_shows_enrolled_fingers(app):
    from fingerprints.core.fingers import Finger
    from fingerprints.gnome.hands_view import FingerVisual

    window, _ = make_window(app, enrolled={"right-index-finger", "left-index-finger"})
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    visuals = {f: b.visual for f, b in window.hands_view.buttons.items()}
    assert visuals[Finger.RIGHT_INDEX_FINGER] is FingerVisual.ENROLLED
    assert visuals[Finger.LEFT_INDEX_FINGER] is FingerVisual.ENROLLED
    assert visuals[Finger.LEFT_THUMB] is FingerVisual.FREE
    window.destroy()


@pytest.mark.parametrize(
    ("kwargs", "page"),
    [({"service_missing": True}, "no-service"), ({"no_reader": True}, "no-reader")],
)
def test_error_pages(app, kwargs, page):
    window, _ = make_window(app, **kwargs)
    run_until(lambda: window.main_stack.get_visible_child_name() == page)
    window.destroy()


def test_enroll_then_test_now(app):
    from fingerprints.core.fingers import Finger
    from fingerprints.core.flows import FlowAction, FlowPhase
    from fingerprints.gnome.enroll_page import EnrollPage
    from fingerprints.gnome.verify_page import VerifyPage

    window, fake = make_window(app, enroll_stages=3)
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    window.start_enroll(Finger.LEFT_THUMB)
    page = window.navigation.get_visible_page()
    assert isinstance(page, EnrollPage)
    run_until(lambda: page.flow.view.phase is FlowPhase.SUCCEEDED)
    assert "left-thumb" in fake.enrolled
    page._on_action(FlowAction.TEST_NOW)
    verify = window.navigation.get_visible_page()
    assert isinstance(verify, VerifyPage)
    run_until(lambda: verify.flow.view.phase is FlowPhase.SUCCEEDED)
    verify._on_action(FlowAction.DONE)
    run_until(lambda: window.navigation.get_visible_page() is window.main_page)
    window.destroy()


def test_closing_during_enrollment_releases_the_reader(app):
    from fingerprints.core.fingers import Finger

    window, fake = make_window(app, step_delay=0.2)
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    window.start_enroll(Finger.LEFT_THUMB)
    run_until(lambda: "enroll_start" in fake.calls)
    window.close()
    run_until(lambda: not window.service.busy, timeout=5)
    assert fake.calls.count("release") >= 1 and not fake.claimed


def test_enrolled_finger_opens_its_menu(app):
    from fingerprints.core.fingers import Finger

    window, _ = make_window(app, enrolled={"right-index-finger"})
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    window._on_finger_activated(None, "right-index-finger")
    button = window.hands_view.buttons[Finger.RIGHT_INDEX_FINGER]
    assert len(button._popovers) == 1
    button._popovers[0].popdown()
    window.destroy()


def test_delete_updates_the_hands(app):
    from fingerprints.core.fingers import Finger
    from fingerprints.gnome.hands_view import FingerVisual

    window, fake = make_window(app, enrolled={"right-index-finger", "left-thumb"})
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    window._run_delete(Finger.LEFT_THUMB)
    button = window.hands_view.buttons[Finger.LEFT_THUMB]
    run_until(lambda: button.visual is FingerVisual.FREE)
    assert fake.enrolled == {"right-index-finger"}
    window._run_delete(None)
    run_until(lambda: not window.enrolled)
    assert not window.lookup_action("delete-all").get_enabled()
    window.destroy()


@pytest.mark.parametrize(
    ("layout", "size"),
    [("side-by-side", (848, 700)), ("stacked", (360, 900)), ("left-only", (848, 700))],
)
def test_hand_captions_sit_under_their_hands(app, layout, size):
    from fingerprints.core.fingers import Hand
    from fingerprints.gnome.hands_view import HandsLayout

    window, _ = make_window(app)
    window.set_default_size(*size)
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    view = window.hands_view
    view.set_layout(HandsLayout(layout))
    run_until(
        lambda: (
            view.geometry is not None
            and set(view.geometry.captions) == ({Hand.LEFT} if layout == "left-only" else set(Hand))
            and view.captions[Hand.LEFT].get_width() > 0
        )
    )
    shown = {hand for hand, label in view.captions.items() if label.get_child_visible()}
    assert shown == ({Hand.LEFT} if layout == "left-only" else {Hand.LEFT, Hand.RIGHT})
    for hand in shown:
        label = view.captions[hand]
        bounds = label.compute_bounds(view)[1]
        assert label.get_width() > 0 and label.get_height() > 0
        assert bounds.get_x() >= 0 and bounds.get_x() + bounds.get_width() <= view.get_width()
        assert bounds.get_y() + bounds.get_height() <= view.get_height()
        # Below the fingertips of its own hand.
        tip = next(b for f, b in view.buttons.items() if f.hand is hand).tip_rectangle()
        assert bounds.get_y() > tip.y
    if layout != "left-only":
        left = view.captions[Hand.LEFT].compute_bounds(view)[1]
        right = view.captions[Hand.RIGHT].compute_bounds(view)[1]
        if layout == "side-by-side":
            assert left.get_x() < right.get_x()
        else:
            assert left.get_y() < right.get_y()
    window.destroy()


OS_RELEASE = ROOT / "tests" / "data" / "os-release"


def test_main_pages_fit_the_minimum_width(app, monkeypatch):
    """Regression: the install command entry made the window need 375 px (minimum is 360).

    Checked with the longest install command (openSUSE) on the "service missing" page.
    """
    from gi.repository import Gtk

    monkeypatch.setenv("FINGERPRINTS_OS_RELEASE", str(OS_RELEASE / "opensuse-tumbleweed"))
    window, _ = make_window(app, service_missing=True)
    run_until(lambda: window.main_stack.get_visible_child_name() == "no-service")
    assert "zypper" in window.install_entry.get_text()
    for page in window.main_stack.get_pages():
        child = page.get_child()
        minimum = child.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
        assert minimum <= 360, f"{page.get_name()} needs {minimum} px"
    window.destroy()


def test_missing_service_shows_the_command_of_the_distribution(app, monkeypatch):
    monkeypatch.setenv("FINGERPRINTS_OS_RELEASE", str(OS_RELEASE / "fedora-43-workstation"))
    window, _ = make_window(app, service_missing=True)
    run_until(lambda: window.main_stack.get_visible_child_name() == "no-service")
    assert window.install_entry.get_text() == "sudo dnf install fprintd fprintd-pam"
    assert window.install_box.get_visible()
    assert window.install_note.get_label()
    assert window.lookup_action("copy-install").get_enabled()
    window.destroy()


def test_unknown_distribution_shows_guidance_without_a_command(app, monkeypatch):
    monkeypatch.setenv("FINGERPRINTS_OS_RELEASE", str(OS_RELEASE / "empty"))
    window, _ = make_window(app, service_missing=True)
    run_until(lambda: window.main_stack.get_visible_child_name() == "no-service")
    assert not window.install_box.get_visible()
    assert "fprintd" in window.install_note.get_label()
    assert not window.lookup_action("copy-install").get_enabled()
    window.destroy()


def test_result_buttons_get_a_real_size(app):
    """Regression: buttons added to a hidden box were left with a 0-width allocation."""
    import time

    from gi.repository import Gdk, GLib

    from fingerprints.core.fingers import Finger
    from fingerprints.core.flows import FlowPhase

    window, _ = make_window(app, enroll_stages=2)
    window.set_default_size(848, 858)
    run_until(lambda: window.main_stack.get_visible_child_name() == "hands")
    window.start_enroll(Finger.LEFT_LITTLE_FINGER)
    page = window.navigation.get_visible_page()
    run_until(lambda: page.flow.view.phase is FlowPhase.SUCCEEDED)
    clock = window.get_frame_clock()
    # Headless backends only lay out when a frame is requested: keep asking for up to 3 s.
    # With the defect the box keeps a stale 0-width allocation forever.
    deadline = time.monotonic() + 3.0
    while page.actions_box.get_width() == 0 and time.monotonic() < deadline:
        clock.request_phase(Gdk.FrameClockPhase.LAYOUT | Gdk.FrameClockPhase.PAINT)
        step_end = time.monotonic() + 0.1
        while time.monotonic() < step_end:
            GLib.MainContext.default().iteration(False)
    assert page.actions_box.get_width() > 0
    button = page.actions_box.get_first_child()
    assert button is not None and button.get_width() > 0
    window.destroy()
