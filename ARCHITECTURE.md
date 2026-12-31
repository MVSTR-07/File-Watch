# FileWatch Architecture

## Design principles

1. Scans are authoritative; filesystem events are advisory.
2. Incomplete observations are visible and never converted into clean results.
3. Monitoring is read-only with respect to configured targets.
4. Modules communicate through small, typed domain objects rather than shared filesystem logic.
5. The standard library is sufficient for the first implementation.

## Component boundaries

```text
CLI
 ├── Configuration loader
 ├── Scanner ──> Discovery ──> Hasher
 │                  │            │
 │                  └────────────┴──> FileRecord / ScanResult
 ├── Baseline service ──> Comparison ──> ChangeEvent
 ├── Monitor ──> Event adapter (optional) ──> targeted scan/reconciliation
 ├── Storage ──> baseline and event repositories
 └── Reporting ──> text and JSON renderers
```

### Configuration

Loads an explicit configuration file and command-line overrides. It validates roots, exclusions, symlink policy, hashing options, scan interval, and storage location before monitoring begins. Configuration must not implicitly expand the monitoring scope.

### Discovery

Walks configured roots using `pathlib`/`os.scandir`, applies exclusions before descending, identifies regular files, and records inaccessible or disappearing paths as structured observations. It detects symlink loops and does not follow symlinked directories by default.

### Hashing

Reads files in bounded chunks with `hashlib.sha256`. It captures a pre-read and post-read stat snapshot. If size, mtime, or another selected stability marker changes during the read, the result is `unstable` and must not replace a valid baseline.

### Domain model

The core model will contain:

- `FileRecord`: canonical path, file type, size, timestamps, selected metadata, SHA-256, and observation status.
- `Baseline`: schema version, creation time, configuration fingerprint, tool version, and file records.
- `ChangeEvent`: event time, path(s), change type, certainty, old/new records where available, and diagnostic details.
- `ScanResult`: scan identity, completeness, observations, changes, warnings, and errors.

Paths are stored in a normalized, platform-aware form. Comparisons preserve the platform's case-sensitivity semantics rather than blindly lowercasing every path.

### Baseline and comparison

Baseline creation is an explicit operation. Comparison computes set differences by canonical path, then compares hash and selected metadata. Rename inference runs only after additions and deletions are identified; matching hashes and compatible file types may produce a `likely_rename` event. Ambiguous matches remain separate add/delete events with an uncertainty warning.

### Storage

SQLite is the planned local store through Python's standard `sqlite3` module. It will contain schema metadata, monitored roots/configuration fingerprint, baseline file records, and append-oriented event history. Transactions protect baseline replacement so a failed write cannot leave a partially updated active baseline.

The storage layer will validate schema version, required fields, and record checksums on read. It will return a corruption result with recovery guidance rather than silently recreating data.

### Monitoring

The first monitor will use periodic authoritative scans. A future event adapter may use `watchdog` or a platform-specific backend, but it will emit hints only. The monitor will debounce bursts, wait briefly for files involved in atomic writes, and then scan. Any overflow, lost-event signal, watcher error, or restart causes a full reconciliation scan.

### Reporting

Reporting consumes domain results and does not inspect the filesystem. Text output prioritizes readable explanations; JSON output uses stable field names and explicit `certainty`, `status`, and `error` fields. Reports distinguish `clean`, `changed`, and `incomplete` outcomes.

## Baseline lifecycle

```text
configured roots
       |
       v
 discovery -> hash -> stability check -> candidate baseline
                                      |
                     complete -------+------ incomplete
                       |                       |
                commit atomically       report uncertainty
                       |
                 future comparison
```

An incomplete scan may be reported and stored as diagnostic history, but it cannot become the trusted baseline without explicit user action.

## Failure behavior

- Permission denied: record an inaccessible observation and mark the scan incomplete.
- File disappears: record a race/lost observation and mark the relevant result uncertain.
- File changes while hashing: discard the hash for baseline purposes and report unstable.
- Baseline missing or corrupt: refuse comparison and explain how to create a replacement.
- Event queue overflow: discard event-derived assumptions and perform a full scan.
- Interrupted process: leave the previous valid baseline active; recover on next run.

## Security boundaries

FileWatch reads only configured roots and its own storage location. It does not execute paths, follow arbitrary commands, upload data, alter monitored files, or claim that local records are protected from a fully privileged attacker.
