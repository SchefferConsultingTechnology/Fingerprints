# SPDX-License-Identifier: GPL-3.0-or-later
"""SC-001: every user-facing core message exists in English and Brazilian Portuguese."""

import subprocess
from pathlib import Path

import pytest

from fingerprints.core import i18n
from fingerprints.core.fingers import Finger
from fingerprints.core.messages import message_for
from fingerprints.core.models import OperationKind
from fingerprints.core.results import ResultKind

ROOT = Path(__file__).resolve().parents[2]
PO = ROOT / "po" / "pt_BR.po"


def _run(*args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


@pytest.fixture(scope="module")
def compiled(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("locale")
    mo_dir = tmp / "pt_BR" / "LC_MESSAGES"
    mo_dir.mkdir(parents=True)
    result = _run("msgfmt", "--check", "-o", str(mo_dir / "fingerprints.mo"), str(PO))
    assert result.returncode == 0, result.stderr
    return tmp


@pytest.fixture(scope="module")
def pot(tmp_path_factory):
    out = tmp_path_factory.mktemp("pot") / "fingerprints.pot"
    result = _run(
        "xgettext",
        "--language=Python",
        "--keyword=_",
        "--keyword=N_",
        "--from-code=UTF-8",
        "--files-from=po/POTFILES",
        "-o",
        str(out),
    )
    assert result.returncode == 0, result.stderr
    return out


def test_no_msgid_is_missing(pot):
    result = _run("msgcmp", str(PO), str(pot))
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("flag", ["--untranslated", "--only-fuzzy"])
def test_no_untranslated_or_fuzzy_entries(flag):
    result = _run("msgattrib", flag, "--no-obsolete", str(PO))
    assert result.returncode == 0, result.stderr
    entries = [line for line in result.stdout.splitlines() if line.startswith('msgid "')]
    # Only the header (msgid "") may appear.
    assert entries in ([], ['msgid ""']), result.stdout


def test_portuguese_is_used_after_setup(compiled):
    i18n.setup(localedir=str(compiled), languages=["pt_BR"])
    assert (
        message_for(ResultKind.ENROLL_COMPLETED, OperationKind.ENROLL)
        == "Pronto! Sua digital foi cadastrada."
    )
    assert message_for(ResultKind.NOT_CENTERED) == "Centralize o dedo no leitor."
    assert Finger.RIGHT_INDEX_FINGER.label() == "Indicador direito"


def test_every_kind_is_translated(compiled):
    english = {k: message_for(k, OperationKind.ENROLL) for k in ResultKind}
    i18n.setup(localedir=str(compiled), languages=["pt_BR"])
    for kind, text in english.items():
        assert message_for(kind, OperationKind.ENROLL) != text, kind
