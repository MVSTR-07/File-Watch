# FileWatch

FileWatch is a lightweight, local-first Python tool for establishing trusted file baselines and detecting changes to explicitly monitored files and directories.

It is designed to be predictable and understandable. It does not upload data, execute monitored files, modify monitored content, or require a cloud service.

## Current status

The project is under incremental development.

Implemented so far:

- Recursive filesystem discovery with exclusions.
- SHA-256 hashing using bounded memory.
- Detection of additions, deletions, content changes, and metadata changes.
- Likely rename detection when content hashes match.
- Explicit handling of inaccessible and unstable file observations.
- In-memory trusted baselines.
- Local SQLite persistence for baselines and event history.
- Periodic monitoring with restart-safe reconciliation against the last stored baseline.

Not implemented yet:

- A user-facing command-line interface.
- Configuration-file loading.
- Optional event-driven filesystem monitoring.
- Machine-readable reports and release packaging metadata.

## Development setup

FileWatch currently uses only the Python standard library at runtime. Tests use `pytest`.

```text
python -m pytest -q
```

The test suite uses temporary directories and does not access or modify user files.

## Current Python API example

The current engine can be used directly from Python:

```python
from pathlib import Path

from filewatch import PeriodicMonitor, SQLiteStore

store = SQLiteStore(Path("filewatch-state.db"))
monitor = PeriodicMonitor([Path("important-data")], store)

# The first complete run establishes the initial baseline.
scan_result, events = monitor.run_once()

# Later runs compare against that baseline and persist detected events.
scan_result, events = monitor.run_once()
for event in events:
    print(event.change_type, event.path, event.certainty)
```

The baseline is not automatically replaced after a change. This is intentional: approving a new trusted state will be an explicit operation in a later CLI milestone.

Keep the SQLite state file outside all monitored roots. FileWatch rejects a state path inside a monitored root so that it cannot report its own database writes as user changes.

## Design and limitations

Periodic scans are authoritative. Filesystem event monitoring will be an optimization only and will require reconciliation after missed events, watcher failures, or restarts.

FileWatch reports what it can verify locally. It cannot prove who changed a file, protect local records from an attacker with control of the host, or provide complete forensic evidence. Permission failures, disappearing files, and files changing while being hashed are reported as incomplete or uncertain observations.

See [REQUIREMENTS.md](REQUIREMENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [TESTING.md](TESTING.md) for the project decisions and development strategy.

## License

FileWatch is released under the MIT License. See [LICENSE](LICENSE).
