# SPDX-License-Identifier: GPL-3.0-or-later
"""Helpers shared by the service tests."""

from conftest import run_until
from fingerprints.core.fake import FakeBackend
from fingerprints.core.results import ResultKind
from fingerprints.core.service import ReaderService


class Recorder:
    """Collects ProgressEvents and offers convenient assertions."""

    def __init__(self):
        self.events = []

    def __call__(self, event):
        self.events.append(event)

    @property
    def touches(self):
        """Events caused by the reader (everything except the READY prompt)."""
        return [e for e in self.events if e.kind is not ResultKind.READY]

    @property
    def finals(self):
        return [e for e in self.events if e.final]

    @property
    def final(self):
        assert len(self.finals) == 1, self.events
        return self.finals[0]

    @property
    def kinds(self):
        return [e.kind for e in self.events]

    def wait(self, timeout: float = 2.0):
        run_until(lambda: self.finals, timeout)
        return self.final


def make_service(inactivity_timeout: float = 0, **fake_kwargs):
    fake = FakeBackend(**fake_kwargs)
    return ReaderService(fake, inactivity_timeout=inactivity_timeout), fake


def wait_status(service):
    box = []
    service.get_status(box.append)
    run_until(lambda: box)
    return box[0]
