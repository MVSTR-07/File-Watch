# FileWatch Requirements

## Scope

FileWatch is a local, open-source Python tool that establishes trusted file baselines and reports changes in explicitly configured files and directories. It is a change-detection tool, not an antivirus product, forensic platform, or automatic remediation system.

## Functional requirements

### Monitoring targets

- A user can configure one or more explicit file or directory roots.
- Directory traversal is recursive by default.
- Duplicate names in different directories remain distinct through canonical paths.
- Exclusions support directory names, file names, and path patterns.
- Symlink behavior is explicit and configurable; the default is not to follow symlinked directories.

### Baselines and scans

- A baseline records the observed state of each included regular file.
- File content is verified with streaming SHA-256 hashing.
- A scan reports additions, deletions, content modifications, metadata modifications, unchanged files, inaccessible paths, unstable reads, and scan errors.
- A baseline is never silently replaced by a failed or incomplete scan.
- A comparison can be performed without modifying monitored files.
- A user can explicitly approve a new baseline through a separate operation.

### Change certainty

- Confirmed changes are based on successful current observation versus a valid baseline.
- Likely renames are inferred only when evidence supports the relationship, such as a matching content hash.
- Rename inference is labeled as likely and never presented as guaranteed identity.
- Missing, inaccessible, unstable, or overflow-affected observations are reported as uncertain rather than as confirmed modifications or deletions.

### Persistence and history

- Baselines and event history are stored locally.
- Stored records include a schema version and integrity checks sufficient to detect corruption.
- Monitoring can resume after interruption by reconciling the current filesystem with the last valid baseline.
- A local tamper-evident record may be provided, but documentation must state that it cannot protect against an attacker controlling the host and storage.

### Reporting and CLI

- The command line supports baseline creation, one-shot comparison, and report output.
- Human-readable output is the default.
- JSON output is available for automation.
- Exit codes distinguish clean, changed, uncertain/incomplete, usage, and internal-error outcomes.
- Reports include timestamps, paths, change types, certainty, and relevant error details.

### Continuous monitoring

- Periodic scanning is authoritative.
- Filesystem events, if enabled, are hints that can trigger an earlier targeted scan.
- Event loss, watcher failure, restart, or ambiguous events trigger reconciliation before a clean result is reported.
- Continuous monitoring never executes commands or changes monitored content.

## Non-functional requirements

- Python standard library only for the initial implementation.
- Cross-platform core behavior on supported Windows, Linux, and macOS versions.
- Bounded memory use during hashing; files are read in chunks.
- Graceful handling of permission errors, disappearing files, large files, and files changing during reads.
- No network calls, telemetry, accounts, cloud services, or mandatory privileged access.
- Clear documentation of platform-specific limitations.
- Tests must cover normal behavior, failures, recovery, and security-sensitive boundaries.

## Explicitly out of scope for the initial release

- Windows Registry monitoring.
- User/process attribution.
- Content diffs.
- Malware scanning, YARA, quarantine, or automatic remediation.
- Remote agents, dashboards, alert services, email, and webhooks.
- Kernel-level monitoring.
- Claims of tamper-proof local storage.
- Executables, installers, or bundled distributions.

## Proposed license

Use the MIT License, subject to owner approval before public release. It is permissive, familiar to Python projects, and compatible with broad reuse. The license decision is not required for the monitoring engine milestone.
