#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Development-only diagnostic tool for the Fingerprints core (not installed).

Exercises the core on the real reader (or the simulated one with --fake) using the same
messages the app will show. See specs/001-fprintd-reader-core/contracts/diag-cli.md.
"""

import argparse
import importlib.util
import logging
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from gi.repository import GLib

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PO_DIR = ROOT / "po"

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_INTERRUPTED = 130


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

from fingerprints.core import i18n  # noqa: E402
from fingerprints.core.distro import current_install_guidance  # noqa: E402
from fingerprints.core.fake import SCENARIOS  # noqa: E402
from fingerprints.core.fingers import Finger  # noqa: E402
from fingerprints.core.i18n import _  # noqa: E402
from fingerprints.core.models import ReaderState  # noqa: E402
from fingerprints.core.results import ScanType  # noqa: E402
from fingerprints.core.service import FAKE_READER_ENV, create_service  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fingerprints-diag", description=__doc__)
    parser.add_argument(
        "--fake", metavar="SCENARIO", choices=sorted(SCENARIOS), help="use the simulated reader"
    )
    parser.add_argument("--lang", metavar="LANG", help="message language (pt_BR, en)")
    parser.add_argument("--debug", action="store_true", help="show raw codes and debug logs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="reader, type, touches and enrolled fingers")
    sub.add_parser("fingers", help="list finger ids and labels")
    enroll = sub.add_parser("enroll", help="enroll a finger")
    enroll.add_argument("finger")
    enroll.add_argument("--replace", action="store_true")
    verify = sub.add_parser("verify", help="test a finger (or any finger)")
    verify.add_argument("finger", nargs="?")
    delete = sub.add_parser("delete", help="delete a finger")
    delete.add_argument("finger")
    sub.add_parser("delete-all", help="delete all fingers of the current user")
    return parser


def setup_language(lang: str | None, tmp: str) -> None:
    if not lang or lang in ("en", "C"):
        i18n.reset()
        return
    po = PO_DIR / f"{lang}.po"
    if not po.exists():
        raise SystemExit(f"fingerprints-diag: no translation for {lang!r} in {PO_DIR}")
    mo_dir = Path(tmp) / lang / "LC_MESSAGES"
    mo_dir.mkdir(parents=True)
    subprocess.run(["msgfmt", "-o", str(mo_dir / "fingerprints.mo"), str(po)], check=True)
    i18n.setup(localedir=tmp, languages=[lang])


def scan_type_label(scan_type: ScanType) -> str:
    return {
        ScanType.PRESS: _("touch"),
        ScanType.SWIPE: _("swipe"),
    }.get(scan_type, _("unknown type"))


class Diag:
    def __init__(self, args):
        self.args = args
        self.loop = GLib.MainLoop()
        self.service = create_service()
        self.exit_code = EXIT_OK
        self.operation = None
        self.interrupted = False

    # ---------------------------------------------------------------- output

    def say(self, text: str = "") -> None:
        print(text, flush=True)

    def raw(self, raw: str | None) -> str:
        return f" [{raw}]" if self.args.debug and raw else ""

    def print_status(self, status) -> None:
        if status.state is not ReaderState.AVAILABLE:
            self.say(status.message + self.raw(status.result.value if status.result else None))
            if status.state is ReaderState.SERVICE_MISSING:
                guidance = current_install_guidance()
                self.say(guidance.note)
                if guidance.command:
                    self.say(f"  {guidance.command}")
            return
        info = status.info
        if info.enroll_stages:
            self.say(
                _("Reader: {name} ({type}, {n} touches)").format(
                    name=info.name, type=scan_type_label(info.scan_type), n=info.enroll_stages
                )
            )
        else:
            self.say(
                _("Reader: {name} ({type})").format(
                    name=info.name, type=scan_type_label(info.scan_type)
                )
            )
        if status.enrolled:
            self.say(_("Enrolled fingers:"))
            for finger in Finger:
                if finger in status.enrolled:
                    self.say(f"  - {finger.label()}" + self.raw(finger.id))
        else:
            self.say(_("No enrolled fingers."))

    def on_event(self, event) -> None:
        if event.operation.value == "enroll" and (
            event.progress or (event.total and not event.final)
        ):
            total = event.total if event.total else "?"
            prefix = f"[{event.progress}/{total}] "
        else:
            prefix = ""
        self.say(prefix + event.message + self.raw(event.raw))
        if event.final:
            if self.interrupted:
                self.exit_code = EXIT_INTERRUPTED
            else:
                self.exit_code = EXIT_OK if event.succeeded else EXIT_FAILED
            self.loop.quit()

    # -------------------------------------------------------------- commands

    def run(self) -> int:
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.on_sigint)
        command = self.args.command
        if command == "fingers":
            for finger in Finger:
                self.say(f"{finger.id:22} {finger.label()}")
            return EXIT_OK
        if command == "status":
            self.service.get_status(self.on_status)
        else:
            self.service.get_status(self.start_operation)
        self.loop.run()
        return self.exit_code

    def on_status(self, status) -> None:
        self.print_status(status)
        self.exit_code = EXIT_OK if status.state is ReaderState.AVAILABLE else EXIT_FAILED
        self.loop.quit()

    def finger_arg(self, value: str | None) -> Finger | None:
        if value is None:
            return None
        try:
            return Finger.from_id(value)
        except ValueError:
            self.say(
                _("Unknown finger: {id}. Use the 'fingers' command to list them.").format(id=value)
            )
            self.exit_code = EXIT_USAGE
            self.loop.quit()
            raise

    def start_operation(self, status) -> None:
        self.print_status(status)
        if status.state is not ReaderState.AVAILABLE:
            self.exit_code = EXIT_FAILED
            self.loop.quit()
            return
        args = self.args
        try:
            finger = self.finger_arg(getattr(args, "finger", None))
        except ValueError:
            return
        if args.command in ("enroll", "delete", "delete-all"):
            self.say(_("The system may ask for your password."))
        if args.command == "enroll":
            self.operation = self.service.enroll(finger, self.on_event, replace=args.replace)
        elif args.command == "verify":
            self.operation = self.service.verify(finger, self.on_event)
        elif args.command == "delete":
            self.operation = self.service.delete(finger, self.on_event)
        elif args.command == "delete-all":
            self.operation = self.service.delete_all(self.on_event)

    def on_sigint(self) -> bool:
        if self.operation is None:
            self.exit_code = EXIT_INTERRUPTED
            self.loop.quit()
            return GLib.SOURCE_REMOVE
        if not self.interrupted:
            self.interrupted = True
            self.operation.cancel()  # the final event quits the loop once released
        return GLib.SOURCE_CONTINUE


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.fake:
        os.environ[FAKE_READER_ENV] = args.fake
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    with tempfile.TemporaryDirectory(prefix="fingerprints-diag-") as tmp:
        setup_language(args.lang, tmp)
        return Diag(args).run()


if __name__ == "__main__":
    sys.exit(main())
