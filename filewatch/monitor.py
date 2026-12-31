"""Periodic authoritative monitoring without automatic baseline replacement."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from pathlib import Path

from .baseline import create_baseline
from .compare import compare_baseline
from .discovery import scan
from .models import Baseline, ChangeEvent, ScanResult
from .storage import SQLiteStore


class PeriodicMonitor:
    """Compare periodic scans to an explicitly approved stored baseline."""

    def __init__(
        self,
        roots: list[Path | str] | tuple[Path | str, ...],
        store: SQLiteStore,
        interval_seconds: float = 60.0,
        exclusions: tuple[str, ...] = (),
        follow_symlinks: bool = False,
    ):
        if interval_seconds <= 0:
            raise ValueError("interval_seconds must be positive")
        storage_path = store.path.resolve(strict=False)
        for supplied_root in roots:
            root_path = Path(supplied_root).expanduser().resolve(strict=False)
            try:
                storage_path.relative_to(root_path)
            except ValueError:
                continue
            raise ValueError("SQLite storage must be outside monitored roots")
        self.roots = roots
        self.store = store
        self.interval_seconds = interval_seconds
        self.exclusions = exclusions
        self.follow_symlinks = follow_symlinks

    def run_once(self) -> tuple[ScanResult, tuple[ChangeEvent, ...]]:
        current = scan(self.roots, self.exclusions, self.follow_symlinks)
        baseline = self.store.load_baseline()
        if baseline is None:
            if current.complete:
                self.store.save_baseline(create_baseline(current))
            return current, ()
        events = compare_baseline(baseline, current)
        self.store.append_events(events, current.scanned_at)
        return current, events

    def run(self, stop: Callable[[], bool] | None = None) -> Iterator[tuple[ScanResult, tuple[ChangeEvent, ...]]]:
        """Yield scan results until stop() returns true or the process is interrupted."""

        should_stop = stop or (lambda: False)
        while not should_stop():
            yield self.run_once()
            if should_stop():
                break
            time.sleep(self.interval_seconds)

