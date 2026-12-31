from filewatch.baseline import create_baseline
from filewatch.discovery import scan
from filewatch.models import ChangeEvent
from filewatch.monitor import PeriodicMonitor
from filewatch.storage import SQLiteStore


def test_baseline_round_trips_through_sqlite(tmp_path):
    root = tmp_path / "watched"
    root.mkdir()
    (root / "file.txt").write_text("content", encoding="utf-8")
    baseline = create_baseline(scan([root]))
    store = SQLiteStore(tmp_path / "state" / "filewatch.db")

    store.save_baseline(baseline)

    loaded = store.load_baseline()
    assert loaded is not None
    assert loaded.roots == baseline.roots
    assert loaded.records == baseline.records


def test_baseline_replacement_is_complete(tmp_path):
    root = tmp_path / "watched"
    root.mkdir()
    path = root / "file.txt"
    path.write_text("one", encoding="utf-8")
    store = SQLiteStore(tmp_path / "state.db")
    store.save_baseline(create_baseline(scan([root])))

    path.write_text("two", encoding="utf-8")
    store.save_baseline(create_baseline(scan([root])))

    assert store.load_baseline().records[next(iter(store.load_baseline().records))].sha256 == \
        next(iter(scan([root]).records.values())).sha256


def test_monitor_bootstraps_once_and_records_changes(tmp_path):
    root = tmp_path / "watched"
    root.mkdir()
    path = root / "file.txt"
    path.write_text("one", encoding="utf-8")
    store = SQLiteStore(tmp_path / "state.db")
    monitor = PeriodicMonitor([root], store, interval_seconds=1)

    first_scan, first_events = monitor.run_once()
    assert first_scan.complete
    assert first_events == ()

    path.write_text("two", encoding="utf-8")
    second_scan, second_events = monitor.run_once()
    assert second_scan.complete
    assert [event.change_type for event in second_events] == ["modified"]
    assert store.list_events()[0]["change_type"] == "modified"


def test_monitor_does_not_replace_baseline_after_change(tmp_path):
    root = tmp_path / "watched"
    root.mkdir()
    path = root / "file.txt"
    path.write_text("one", encoding="utf-8")
    store = SQLiteStore(tmp_path / "state.db")
    monitor = PeriodicMonitor([root], store, interval_seconds=1)
    monitor.run_once()
    original_hash = next(iter(store.load_baseline().records.values())).sha256

    path.write_text("two", encoding="utf-8")
    monitor.run_once()

    assert next(iter(store.load_baseline().records.values())).sha256 == original_hash


def test_incomplete_initial_scan_is_not_saved(tmp_path):
    store = SQLiteStore(tmp_path / "state.db")
    monitor = PeriodicMonitor([tmp_path / "missing"], store, interval_seconds=1)

    current, events = monitor.run_once()

    assert not current.complete
    assert events == ()
    assert store.load_baseline() is None


def test_storage_inside_monitored_root_is_rejected(tmp_path):
    root = tmp_path / "watched"
    root.mkdir()
    store = SQLiteStore(root / "state.db")

    try:
        PeriodicMonitor([root], store, interval_seconds=1)
    except ValueError as exc:
        assert "outside monitored roots" in str(exc)
    else:
        raise AssertionError("monitor accepted storage inside a monitored root")

