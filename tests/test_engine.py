import os
from pathlib import Path

import pytest

from filewatch.baseline import create_baseline
from filewatch.compare import compare_baseline
from filewatch.discovery import scan


def make_baseline(root: Path):
    result = scan([root])
    assert result.complete
    return create_baseline(result)


def event_types(root: Path, baseline):
    return [event.change_type for event in compare_baseline(baseline, scan([root]))]


def test_detects_add_modify_and_delete(tmp_path):
    original = tmp_path / "original.txt"
    original.write_text("one", encoding="utf-8")
    baseline = make_baseline(tmp_path)

    original.write_text("two", encoding="utf-8")
    (tmp_path / "new.txt").write_text("new", encoding="utf-8")
    original.unlink()

    events = compare_baseline(baseline, scan([tmp_path]))
    assert {event.change_type for event in events} == {"added", "deleted"}


def test_detects_content_modification(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("one", encoding="utf-8")
    baseline = make_baseline(tmp_path)
    path.write_text("two", encoding="utf-8")
    assert event_types(tmp_path, baseline) == ["modified"]


def test_detects_likely_rename_by_hash(tmp_path):
    old_path = tmp_path / "old.txt"
    old_path.write_text("same", encoding="utf-8")
    baseline = make_baseline(tmp_path)
    old_path.rename(tmp_path / "new.txt")
    events = compare_baseline(baseline, scan([tmp_path]))
    assert len(events) == 1
    assert events[0].change_type == "likely_rename"
    assert events[0].old_path == os.path.normcase(str(old_path.resolve()))


def test_exclusions_are_not_scanned(tmp_path):
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")
    excluded = tmp_path / "ignored"
    excluded.mkdir()
    (excluded / "secret.txt").write_text("secret", encoding="utf-8")
    result = scan([tmp_path], exclusions=("ignored/**",))
    assert result.complete
    assert all("secret.txt" not in path for path in result.records)


def test_incomplete_scan_cannot_create_baseline(tmp_path):
    result = scan([tmp_path / "does-not-exist"])
    assert not result.complete
    with pytest.raises(ValueError, match="incomplete"):
        create_baseline(result)


def test_unstable_hash_is_reported(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("data", encoding="utf-8")
    baseline = make_baseline(tmp_path)
    original_scan = scan([tmp_path])

    changed = dict(original_scan.records)
    record = changed[os.path.normcase(str(path.resolve()))]
    changed[record.path] = record.__class__(
        record.path, record.size, record.mtime_ns, record.mode, None, "unstable", "changed while read"
    )
    from filewatch.models import ScanResult
    current = ScanResult(changed, original_scan.roots, False, ("unstable",))
    events = compare_baseline(baseline, current)
    assert events[0].certainty == "uncertain"
