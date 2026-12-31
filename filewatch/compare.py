"""Baseline-to-current-scan comparison."""

from __future__ import annotations

from collections import defaultdict

from .models import Baseline, ChangeEvent, FileRecord, ScanResult


def _same_content(old: FileRecord, new: FileRecord) -> bool:
    return old.sha256 is not None and old.sha256 == new.sha256


def compare_baseline(baseline: Baseline, current: ScanResult) -> tuple[ChangeEvent, ...]:
    """Compare records and label incomplete observations as uncertain."""

    old_records = baseline.records
    new_records = current.records
    added = set(new_records) - set(old_records)
    deleted = set(old_records) - set(new_records)
    events: list[ChangeEvent] = []
    certainty = "confirmed" if current.complete else "uncertain"

    deleted_by_hash: dict[str, list[str]] = defaultdict(list)
    added_by_hash: dict[str, list[str]] = defaultdict(list)
    for path in deleted:
        if old_records[path].sha256:
            deleted_by_hash[old_records[path].sha256].append(path)
    for path in added:
        if new_records[path].sha256:
            added_by_hash[new_records[path].sha256].append(path)

    matched_added: set[str] = set()
    matched_deleted: set[str] = set()
    for digest, old_paths in deleted_by_hash.items():
        new_paths = added_by_hash.get(digest, [])
        if len(old_paths) == 1 and len(new_paths) == 1:
            old_path, new_path = old_paths[0], new_paths[0]
            events.append(
                ChangeEvent("likely_rename", new_path, "likely", old_path,
                            "matching SHA-256 content")
            )
            matched_added.add(new_path)
            matched_deleted.add(old_path)

    for path in sorted(added - matched_added):
        events.append(ChangeEvent("added", path, certainty))
    for path in sorted(deleted - matched_deleted):
        events.append(ChangeEvent("deleted", path, certainty))

    for path in sorted(set(old_records) & set(new_records)):
        old, new = old_records[path], new_records[path]
        if old.status != "ok" or new.status != "ok":
            events.append(ChangeEvent("modified", path, "uncertain", detail="unusable observation"))
        elif old.sha256 != new.sha256:
            events.append(ChangeEvent("modified", path, certainty))
        elif (old.size, old.mtime_ns, old.mode) != (new.size, new.mtime_ns, new.mode):
            events.append(ChangeEvent("metadata_changed", path, certainty))

    return tuple(events)

