# SPDX-License-Identifier: GPL-3.0-or-later
"""Value types shared by the core and its users (see data-model.md)."""

from dataclasses import dataclass, field
from enum import Enum

from .fingers import Finger
from .results import ResultKind, ScanType


class ReaderState(Enum):
    AVAILABLE = "available"
    NO_READER = "no-reader"
    SERVICE_MISSING = "service-missing"
    ERROR = "error"


class OperationKind(Enum):
    ENROLL = "enroll"
    VERIFY = "verify"
    DELETE = "delete"
    DELETE_ALL = "delete-all"


class OperationState(Enum):
    IDLE = "idle"
    CLAIMING = "claiming"
    WAITING_AUTH = "waiting-auth"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def finished(self) -> bool:
        return self in (
            OperationState.SUCCEEDED,
            OperationState.FAILED,
            OperationState.CANCELLED,
        )


@dataclass(frozen=True)
class ReaderInfo:
    name: str
    scan_type: ScanType
    enroll_stages: int | None


@dataclass(frozen=True)
class ReaderStatus:
    state: ReaderState
    info: ReaderInfo | None = None
    enrolled: frozenset[Finger] = field(default_factory=frozenset)
    result: ResultKind | None = None
    message: str = ""


@dataclass(frozen=True)
class ProgressEvent:
    operation: OperationKind
    kind: ResultKind
    final: bool
    succeeded: bool
    progress: int
    total: int | None
    message: str
    raw: str | None = None
