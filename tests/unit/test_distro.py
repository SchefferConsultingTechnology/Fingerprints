# SPDX-License-Identifier: GPL-3.0-or-later
"""Distribution detection and fprintd install guidance (specs/003-packaging-flatpak)."""

from pathlib import Path

import pytest

from fingerprints.core import distro
from fingerprints.core.distro import DistroFamily as F

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "os-release"

EXPECTED_FAMILY = {
    "debian-13": F.DEBIAN,
    "ubuntu-24.04": F.DEBIAN,
    "linuxmint-22": F.DEBIAN,
    "pop-24.04": F.DEBIAN,
    "fedora-43-workstation": F.FEDORA,
    "fedora-43-silverblue": F.FEDORA_ATOMIC,
    "bazzite": F.FEDORA_ATOMIC,
    "rocky-10": F.FEDORA,
    "arch": F.ARCH,
    "manjaro": F.ARCH,
    "opensuse-tumbleweed": F.OPENSUSE,
    "opensuse-leap-16": F.OPENSUSE,
    "geckolinux": F.OPENSUSE,
    "flatpak-runtime": F.UNKNOWN,
    "empty": F.UNKNOWN,
    "no-id": F.UNKNOWN,
    "quoting": F.DEBIAN,
}

EXPECTED_COMMAND = {
    F.DEBIAN: "sudo apt install fprintd libpam-fprintd",
    F.FEDORA: "sudo dnf install fprintd fprintd-pam",
    F.FEDORA_ATOMIC: "rpm-ostree install fprintd fprintd-pam",
    F.ARCH: "sudo pacman -S fprintd",
    F.OPENSUSE: "sudo zypper install fprintd fprintd-pam",
    F.UNKNOWN: None,
}


def test_every_sample_has_an_expectation():
    assert {p.name for p in SAMPLES.iterdir()} == set(EXPECTED_FAMILY)


@pytest.mark.parametrize(("name", "family"), sorted(EXPECTED_FAMILY.items()))
def test_family_of_each_sample(name, family):
    os_release = distro.read_os_release([str(SAMPLES / name)])
    assert distro.detect_family(os_release) is family


@pytest.mark.parametrize(("family", "command"), list(EXPECTED_COMMAND.items()))
def test_command_of_each_family(family, command):
    guidance = distro.install_guidance(family)
    assert guidance.family is family
    assert guidance.command == command
    assert guidance.note.strip()


def test_unknown_family_asks_for_the_fprintd_package():
    note = distro.install_guidance(F.UNKNOWN).note
    assert "fprintd" in note


def test_immutable_fedora_says_to_restart():
    note = distro.install_guidance(F.FEDORA_ATOMIC).note.lower()
    assert "restart" in note


def test_parse_handles_quotes_comments_and_junk():
    parsed = distro.parse_os_release((SAMPLES / "quoting").read_text())
    assert parsed.id == "debian"
    assert parsed.id_like == ("ubuntu", "debian")
    assert parsed.variant_id == ""
    assert parsed.pretty_name == 'Quoting "test" $ok'
    assert parsed.ostree is False


def test_parse_reads_ostree_and_lowercases_ids():
    parsed = distro.parse_os_release('ID="Fedora"\nVARIANT_ID=Silverblue\nOSTREE_VERSION=43.1\n')
    assert (parsed.id, parsed.variant_id, parsed.ostree) == ("fedora", "silverblue", True)


def test_parse_survives_unbalanced_quotes():
    parsed = distro.parse_os_release("ID=\"debian\nID_LIKE='arch\n")
    assert parsed.id == "debian"
    assert parsed.id_like == ("arch",)


def test_id_wins_over_id_like():
    os_release = distro.parse_os_release("ID=arch\nID_LIKE=debian\n")
    assert distro.detect_family(os_release) is F.ARCH


def test_first_known_id_like_entry_wins():
    os_release = distro.parse_os_release('ID=something\nID_LIKE="foo fedora debian"\n')
    assert distro.detect_family(os_release) is F.FEDORA


def test_none_is_unknown():
    assert distro.detect_family(None) is F.UNKNOWN


def test_reads_the_first_readable_file(tmp_path):
    host = tmp_path / "host-os-release"
    etc = tmp_path / "etc-os-release"
    host.write_text("ID=fedora\n")
    etc.write_text("ID=org.gnome.Platform\n")
    missing = tmp_path / "missing"
    os_release = distro.read_os_release([str(missing), str(host), str(etc)])
    assert os_release.id == "fedora"


def test_unreadable_files_are_skipped(tmp_path):
    folder = tmp_path / "a-directory"
    folder.mkdir()
    etc = tmp_path / "etc-os-release"
    etc.write_text("ID=arch\n")
    assert distro.read_os_release([str(folder), str(etc)]).id == "arch"


def test_nothing_readable_gives_none(tmp_path):
    assert distro.read_os_release([str(tmp_path / "nope")]) is None


def test_default_order_prefers_the_host_file():
    assert distro.OS_RELEASE_PATHS == (
        "/run/host/os-release",
        "/etc/os-release",
        "/usr/lib/os-release",
    )


def test_environment_variable_overrides_the_system(monkeypatch, tmp_path):
    fake = tmp_path / "os-release"
    fake.write_text("ID=manjaro\nID_LIKE=arch\n")
    monkeypatch.setenv(distro.OS_RELEASE_ENV, str(fake))
    assert distro.read_os_release().id == "manjaro"
    assert distro.current_install_guidance().command == EXPECTED_COMMAND[F.ARCH]


def test_environment_variable_pointing_nowhere_falls_back(monkeypatch, tmp_path):
    monkeypatch.setenv(distro.OS_RELEASE_ENV, str(tmp_path / "missing"))
    monkeypatch.setattr(distro, "OS_RELEASE_PATHS", (str(SAMPLES / "debian-13"),))
    assert distro.read_os_release().id == "debian"


def test_guidance_is_immutable():
    guidance = distro.install_guidance(F.DEBIAN)
    with pytest.raises(AttributeError):
        guidance.command = "rm -rf /"
