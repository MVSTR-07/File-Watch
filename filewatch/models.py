"""Domain objects used by the scan-based engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

ObservationStatus = Literal["ok", "inaccessible", "unstable", "missing"]
ChangeType = Literal[
    "added", "deleted", "modified", "metadata_changed", "likely_rename"
]
Certainty = Literal["confirmed", "likely", "uncertain"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class FileRecord:
    """Observed state of one regular file."""

    path: str
    size: int | None
    mtime_ns: int | None
    mode: int | None
    sha256: str | None
    status: ObservationStatus = "ok"
    error: str | None = None


@dataclass(frozen=True)
class ScanResult:
    """Output of a filesystem scan."""

    records: dict[str, FileRecord]
    roots: tuple[str, ...]
    complete: bool
    issues: tuple[str, ...] = ()
    scanned_at: str = field(default_factory=utc_now)


@dataclass(frozen=True)
class Baseline:
    """A trusted, complete set of file observations."""

    records: dict[str, FileRecord]
    roots: tuple[str, ...]
    created_at: str = field(default_factory=utc_now)
    schema_version: int = 1


@dataclass(frozen=True)
class ChangeEvent:
    """A difference between a baseline and a current scan."""

    change_type: ChangeType
    path: str
    certainty: Certainty
    old_path: str | None = None
    detail: str | None = None

