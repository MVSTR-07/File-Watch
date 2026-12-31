# FileWatch Testing Strategy

## Test layers

### Unit tests

- Path normalization and platform case behavior.
- Exclusion matching and symlink policy.
- Chunked SHA-256 hashing.
- Stable versus unstable file reads.
- File-record comparison.
- Add, delete, modify, metadata-change, and likely-rename classification.
- Ambiguous rename handling.
- Exit-code mapping and JSON serialization.

### Component tests

- Discovery over nested temporary directories.
- Permission and disappearing-file handling where the platform permits reliable simulation.
- Baseline creation and comparison through the storage layer.
- Atomic transaction behavior during baseline replacement.
- Corrupt and unsupported baseline handling.
- Event-to-targeted-scan behavior when an event adapter exists.

### End-to-end tests

- Create a temporary tree, establish a baseline, make each supported change, and verify the report.
- Restart between baseline and comparison.
- Verify excluded paths do not affect results.
- Verify incomplete scans never produce a clean result.
- Verify CLI text, JSON, and exit codes.

### Platform tests

Run the supported test suite on Windows, Linux, and macOS where available. Platform-specific tests cover path case, permissions, symlinks, atomic replacement, rename behavior, and long paths.

### Performance tests

- Large files are hashed with bounded memory.
- Directory scans have recorded timing and file-count fixtures.
- Reports remain usable for large change sets.
- No performance claim is made until measurements exist.

## Test safety

All tests operate in temporary directories and use generated content. They do not monitor user directories, modify repository files, execute monitored files, or require network access.

## Quality gates per milestone

1. Relevant automated tests pass.
2. Practical smoke test succeeds.
3. Failure paths have explicit tests or documented platform constraints.
4. Documentation matches implemented behavior.
5. Git diff is reviewed for unrelated changes.
