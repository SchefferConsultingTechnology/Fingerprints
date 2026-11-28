# SPDX-License-Identifier: GPL-3.0-or-later
"""Constitution checks: Principle I (core without UI, D-Bus isolated) and VI (SPDX)."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "src" / "core"
UI_MODULES = {"Gtk", "Adw", "Gdk", "PySide6", "PyQt5", "PyQt6"}
SPDX = "SPDX-License-Identifier: GPL-3.0-or-later"


def core_files():
    return sorted(CORE.glob("*.py"))


def imported_names(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.update(alias.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            names.update((node.module or "").split("."))
            names.update(alias.name for alias in node.names)
    return names


@pytest.mark.parametrize("path", core_files(), ids=lambda p: p.name)
def test_core_does_not_import_ui_toolkits(path):
    assert not (imported_names(path) & UI_MODULES)


@pytest.mark.parametrize("path", core_files(), ids=lambda p: p.name)
def test_dbus_is_only_used_in_fprint_py(path):
    if path.name == "fprint.py":
        return
    source = path.read_text()
    for token in ("Gio.DBus", "Gio.bus_get", "Gio.BusType", "import Gio"):
        assert token not in source, f"{path.name} uses {token}"


def project_sources():
    files = [*ROOT.joinpath("src").rglob("*.py"), *ROOT.joinpath("tests").rglob("*.py")]
    files.append(ROOT / "tools" / "fingerprints-diag")
    files.extend(ROOT.joinpath("tools").glob("*.py"))
    return sorted(files)


@pytest.mark.parametrize("path", project_sources(), ids=lambda p: str(p.relative_to(ROOT)))
def test_every_source_file_has_the_spdx_header(path):
    head = path.read_text().splitlines()[:3]
    assert any(SPDX in line for line in head)
