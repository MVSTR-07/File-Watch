"""SQLite persistence for baselines and detected change events."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Baseline, ChangeEvent, FileRecord

SCHEMA_VERSION = 1


def _record_payload(record: FileRecord) -> dict[str, object]:
    return {
        "path": record.path,
        "size": record.size,
        "mtime_ns": record.mtime_ns,
        "mode": record.mode,
        "sha256": record.sha256,
        "status": record.status,
        "error": record.error,
    }


def _record_from_payload(payload: str) -> FileRecord:
    values = json.loads(payload)
    return FileRecord(**values)


class SQLiteStore:
    """A local store whose baseline replacement is transactionally atomic."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS baseline_files (
                    path TEXT PRIMARY KEY,
                    record_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    detected_at TEXT NOT NULL,
                    change_type TEXT NOT NULL,
                    path TEXT NOT NULL,
                    old_path TEXT,
                    certainty TEXT NOT NULL,
                    detail TEXT
                );
                """
            )
            connection.execute(
                "INSERT OR REPLACE INTO metadata(key, value) VALUES('schema_version', ?)",
                (str(SCHEMA_VERSION),),
            )

    def save_baseline(self, baseline: Baseline) -> None:
        """Replace the active baseline in one transaction."""

        payload = json.dumps(
            {
                "roots": baseline.roots,
                "created_at": baseline.created_at,
                "schema_version": baseline.schema_version,
            },
            sort_keys=True,
        )
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DELETE FROM baseline_files")
            connection.execute(
                "INSERT OR REPLACE INTO metadata(key, value) VALUES('baseline', ?)",
                (payload,),
            )
            connection.executemany(
                "INSERT INTO baseline_files(path, record_json) VALUES(?, ?)",
                (
                    (path, json.dumps(_record_payload(record), sort_keys=True))
                    for path, record in baseline.records.items()
                ),
            )

    def load_baseline(self) -> Baseline | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM metadata WHERE key='baseline'"
            ).fetchone()
            if row is None:
                return None
            metadata = json.loads(row["value"])
            rows = connection.execute(
                "SELECT path, record_json FROM baseline_files ORDER BY path"
            ).fetchall()
            records = {
                item["path"]: _record_from_payload(item["record_json"])
                for item in rows
            }
            return Baseline(
                records=records,
                roots=tuple(metadata["roots"]),
                created_at=metadata["created_at"],
                schema_version=int(metadata["schema_version"]),
            )

    def append_events(self, events: tuple[ChangeEvent, ...], detected_at: str) -> None:
        with self._connect() as connection:
            connection.executemany(
                """
                INSERT INTO events(
                    detected_at, change_type, path, old_path, certainty, detail
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    (
                        detected_at,
                        event.change_type,
                        event.path,
                        event.old_path,
                        event.certainty,
                        event.detail,
                    )
                    for event in events
                ),
            )

    def list_events(self) -> tuple[dict[str, object], ...]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT detected_at, change_type, path, old_path, certainty, detail "
                "FROM events ORDER BY id"
            ).fetchall()
            return tuple(dict(row) for row in rows)

