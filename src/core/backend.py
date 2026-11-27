# SPDX-License-Identifier: GPL-3.0-or-later
"""Thin layer between ReaderService and fprintd (contracts/backend.md).

Every method is asynchronous: the result is passed to ``cb`` in a later main loop
iteration, either the value or a :class:`BackendError`.
"""

from collections.abc import Callable
from typing import Any, Protocol

from .models import ReaderInfo
from .results import ResultKind

DeviceHandle = Any
"""Opaque device reference (object path for D-Bus, the fake itself for tests)."""

Callback = Callable[[Any], None]
StatusListener = Callable[[str, str, bool], None]
"""``on_status(signal, result, done)`` with ``signal`` in {"enroll", "verify"}."""


class BackendError(Exception):
    """A classified failure. ``raw`` keeps the technical name for diagnostics only."""

    def __init__(self, kind: ResultKind, raw: str = ""):
        super().__init__(f"{kind.value}: {raw}")
        self.kind = kind
        self.raw = raw


class Backend(Protocol):
    def get_device(self, cb: Callback) -> None: ...
    def list_enrolled(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def claim(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def release(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def get_info(
        self, dev: DeviceHandle, cb: Callable[[ReaderInfo | BackendError], None]
    ) -> None: ...
    def enroll_start(self, dev: DeviceHandle, finger_id: str, cb: Callback) -> None: ...
    def enroll_stop(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def verify_start(self, dev: DeviceHandle, finger_id: str, cb: Callback) -> None: ...
    def verify_stop(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def delete_finger(self, dev: DeviceHandle, finger_id: str, cb: Callback) -> None: ...
    def delete_all(self, dev: DeviceHandle, cb: Callback) -> None: ...
    def connect_status(
        self, dev: DeviceHandle, on_status: StatusListener
    ) -> Callable[[], None]: ...
