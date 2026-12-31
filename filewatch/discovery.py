"""Filesystem discovery for configured roots."""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import cast

from .hashing import hash_file
from .models import FileRecord, ObservationStatus, ScanResult


def _canonical(path: Path) -> str:
    return os.path.normcase(str(path.resolve(strict=False)))


def _excluded(path: Path, root: Path, patterns: tuple[str, ...]) -> bool:
    relative = path.relative_to(root).as_posix()
    candidates = (relative, path.name, path.as_posix())
    return any(
        fnmatch.fnmatch(candidate, pattern)
        for candidate in candidates
        for pattern in patterns
    )


def _error_record(path: Path, status: ObservationStatus, error: str) -> FileRecord:
    return FileRecord(_canonical(path), None, None, None, None, status, error)


def scan(
    roots: list[Path | str] | tuple[Path | str, ...],
    exclusions: tuple[str, ...] = (),
    follow_symlinks: bool = False,
) -> ScanResult:
    """Scan explicit roots without following directory symlinks by default."""

    records: dict[str, FileRecord] = {}
    issues: list[str] = []
    complete = True
    canonical_roots: list[str] = []

    for supplied_root in roots:
        root = Path(supplied_root).expanduser()
        canonical_roots.append(_canonical(root))
        try:
            root.stat()
        except OSError as exc:
            records[_canonical(root)] = _error_record(root, "inaccessible", str(exc))
            issues.append(f"cannot access root {root}: {exc}")
            complete = False
            continue

        if root.is_file():
            if not _excluded(root, root.parent, exclusions):
                result = hash_file(root)
                records[_canonical(root)] = FileRecord(
                    _canonical(root), result.size, result.mtime_ns, result.mode,
                    result.sha256, cast(ObservationStatus, result.status), result.error,
                )
                if result.status != "ok":
                    complete = False
                    issues.append(f"{result.status}: {root}: {result.error}")
            continue
        if not root.is_dir():
            issues.append(f"root is not a regular file or directory: {root}")
            complete = False
            continue

        try:
            walker = os.walk(root, followlinks=follow_symlinks)
            for current, directory_names, file_names in walker:
                current_path = Path(current)
                kept_directories: list[str] = []
                for directory_name in directory_names:
                    directory_path = current_path / directory_name
                    if _excluded(directory_path, root, exclusions):
                        continue
                    if directory_path.is_symlink() and not follow_symlinks:
                        continue
                    kept_directories.append(directory_name)
                directory_names[:] = kept_directories

                for file_name in file_names:
                    path = current_path / file_name
                    if _excluded(path, root, exclusions):
                        continue
                    if path.is_symlink() and not follow_symlinks:
                        continue
                    try:
                        if not path.is_file():
                            continue
                    except OSError as exc:
                        records[_canonical(path)] = _error_record(path, "inaccessible", str(exc))
                        issues.append(f"cannot inspect {path}: {exc}")
                        complete = False
                        continue
                    result = hash_file(path)
                    records[_canonical(path)] = FileRecord(
                        _canonical(path), result.size, result.mtime_ns, result.mode,
                        result.sha256, cast(ObservationStatus, result.status), result.error,
                    )
                    if result.status != "ok":
                        complete = False
                        issues.append(f"{result.status}: {path}: {result.error}")
        except OSError as exc:
            issues.append(f"cannot walk root {root}: {exc}")
            complete = False

    return ScanResult(records, tuple(canonical_roots), complete, tuple(issues))

