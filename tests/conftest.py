# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared test setup: registers src/ as the ``fingerprints`` package and drives GLib."""

import importlib.util
import sys
import time
from pathlib import Path

import pytest
from gi.repository import GLib

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def _register_package() -> None:
    if "fingerprints" in sys.modules:
        return
    spec = importlib.util.spec_from_file_location(
        "fingerprints", SRC / "__init__.py", submodule_search_locations=[str(SRC)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["fingerprints"] = module
    spec.loader.exec_module(module)


_register_package()


def run_until(predicate, timeout: float = 2.0) -> None:
    """Iterate the default GLib main context until ``predicate()`` is true."""
    ctx = GLib.MainContext.default()
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > deadline:
            pytest.fail(f"condition not reached within {timeout}s")
        ctx.iteration(False)
        if not ctx.pending():
            time.sleep(0.001)


def drain(duration: float = 0.0) -> None:
    """Process pending GLib events (optionally for ``duration`` seconds)."""
    ctx = GLib.MainContext.default()
    deadline = time.monotonic() + duration
    while True:
        while ctx.pending():
            ctx.iteration(False)
        if time.monotonic() >= deadline:
            break
        time.sleep(0.001)


@pytest.fixture(autouse=True)
def _drain_main_context():
    yield
    drain()


@pytest.fixture(autouse=True)
def _english_messages():
    from fingerprints.core import i18n

    i18n.setup(languages=["en"], localedir=None)
    yield
    i18n.reset()
