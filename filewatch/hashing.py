"""Bounded-memory and stable-read file hashing."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class HashResult:
    sha256: str | None
    size: int | None
    mtime_ns: int | None
    mode: int | None
    status: Literal["ok", "inaccessible", "unstable", "missing"]
    error: str | None = None


def hash_file(path: Path, chunk_size: int = CHUNK_SIZE) -> HashResult:
    """Hash a file and reject reads that changed during hashing."""

    try:
        before = path.stat()
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(chunk_size):
                digest.update(chunk)
        after = path.stat()
    except FileNotFoundError as exc:
        return HashResult(None, None, None, None, "missing", str(exc))
    except OSError as exc:
        return HashResult(None, None, None, None, "inaccessible", str(exc))

    stable = (
        before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and getattr(before, "st_ino", None) == getattr(after, "st_ino", None)
    )
    if not stable:
        return HashResult(
            None,
            after.st_size,
            after.st_mtime_ns,
            after.st_mode,
            "unstable",
            "file changed while it was being hashed",
        )
    return HashResult(
        digest.hexdigest(),
        after.st_size,
        after.st_mtime_ns,
        after.st_mode,
        "ok",
    )

