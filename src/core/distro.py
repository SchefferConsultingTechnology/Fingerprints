# SPDX-License-Identifier: GPL-3.0-or-later
"""Which distribution runs the fprintd service, and how to install it there.

Reads ``os-release`` (the systemd standard). Inside Flatpak, ``/etc/os-release`` describes the
runtime, so the host's copy at ``/run/host/os-release`` comes first; outside the sandbox that
file does not exist (toolbox/distrobox also mount the host there, which is still the right
answer: fprintd must be installed on the host). See specs/003-packaging-flatpak/research.md R6–R8.
"""

import os
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from .i18n import N_, _

OS_RELEASE_ENV = "FINGERPRINTS_OS_RELEASE"
OS_RELEASE_PATHS = ("/run/host/os-release", "/etc/os-release", "/usr/lib/os-release")


@dataclass(frozen=True)
class OsRelease:
    id: str = ""
    id_like: tuple[str, ...] = ()
    variant_id: str = ""
    ostree: bool = False
    pretty_name: str = ""


class DistroFamily(Enum):
    DEBIAN = "debian"
    FEDORA = "fedora"
    FEDORA_ATOMIC = "fedora-atomic"
    ARCH = "arch"
    OPENSUSE = "opensuse"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class InstallGuidance:
    family: DistroFamily
    command: str | None
    note: str


# os-release ID (or ID_LIKE entry) → family.
_FAMILY_OF_ID = {
    "debian": DistroFamily.DEBIAN,
    "ubuntu": DistroFamily.DEBIAN,
    "fedora": DistroFamily.FEDORA,
    "rhel": DistroFamily.FEDORA,
    "centos": DistroFamily.FEDORA,
    "arch": DistroFamily.ARCH,
    "suse": DistroFamily.OPENSUSE,
    "opensuse": DistroFamily.OPENSUSE,
}
_FEDORA_ATOMIC_VARIANTS = {"silverblue", "kinoite", "sericea", "onyx", "cosmic-atomic"}

_COMMANDS = {
    DistroFamily.DEBIAN: "sudo apt install fprintd libpam-fprintd",
    DistroFamily.FEDORA: "sudo dnf install fprintd fprintd-pam",
    DistroFamily.FEDORA_ATOMIC: "rpm-ostree install fprintd fprintd-pam",
    DistroFamily.ARCH: "sudo pacman -S fprintd",
    DistroFamily.OPENSUSE: "sudo zypper install fprintd fprintd-pam",
}

_NOTE_COMMAND = N_("Run this command in a terminal:")
_NOTES = {
    DistroFamily.FEDORA_ATOMIC: N_("Run this command in a terminal and restart the computer:"),
    DistroFamily.UNKNOWN: N_(
        'Install the "fprintd" package with the package manager of your distribution.'
    ),
}


_ESCAPE = re.compile(r"\\([$\"\\`])")


def _unquote(value: str) -> str:
    """os-release values: optional single or double quotes; \\$ \\" \\\\ \\` are escapes."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        quote, value = value[0], value[1:-1]
        return _ESCAPE.sub(r"\1", value) if quote == '"' else value
    return _ESCAPE.sub(r"\1", value.strip("\"'"))  # unquoted or unbalanced quotes


def parse_os_release(text: str) -> OsRelease:
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _sep, value = line.partition("=")
        key = key.strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        values[key] = _unquote(value)
    return OsRelease(
        id=values.get("ID", "").lower(),
        id_like=tuple(values.get("ID_LIKE", "").lower().split()),
        variant_id=values.get("VARIANT_ID", "").lower(),
        ostree="OSTREE_VERSION" in values,
        pretty_name=values.get("PRETTY_NAME", ""),
    )


def read_os_release(paths: Sequence[str] | None = None) -> OsRelease | None:
    """The first readable os-release, or ``None``. Never raises."""
    if paths is None:
        override = os.environ.get(OS_RELEASE_ENV)
        paths = ((override,) if override else ()) + tuple(OS_RELEASE_PATHS)
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                return parse_os_release(file.read())
        except OSError:
            continue
    return None


def _family_of(name: str) -> DistroFamily | None:
    if name.startswith("opensuse"):
        return DistroFamily.OPENSUSE
    return _FAMILY_OF_ID.get(name)


def detect_family(os_release: OsRelease | None) -> DistroFamily:
    if os_release is None:
        return DistroFamily.UNKNOWN
    family = _family_of(os_release.id)
    if family is None:
        family = next(
            (f for f in map(_family_of, os_release.id_like) if f is not None),
            DistroFamily.UNKNOWN,
        )
    if family is DistroFamily.FEDORA and (
        os_release.ostree or os_release.variant_id in _FEDORA_ATOMIC_VARIANTS
    ):
        return DistroFamily.FEDORA_ATOMIC
    return family


def install_guidance(family: DistroFamily) -> InstallGuidance:
    return InstallGuidance(
        family=family,
        command=_COMMANDS.get(family),
        note=_(_NOTES.get(family, _NOTE_COMMAND)),
    )


def current_install_guidance() -> InstallGuidance:
    """Guidance for the system this app runs on (the host, when inside Flatpak)."""
    return install_guidance(detect_family(read_os_release()))
