"""Creation of trusted in-memory baselines."""

from __future__ import annotations

from .discovery import scan
from .models import Baseline


def create_baseline(scan_result):
    """Create a baseline only from a complete scan."""

    if not scan_result.complete:
        raise ValueError("cannot create a trusted baseline from an incomplete scan")
    return Baseline(dict(scan_result.records), scan_result.roots)


def baseline_from_roots(roots, exclusions=(), follow_symlinks=False):
    """Scan roots and create a trusted baseline when possible."""

    return create_baseline(scan(roots, exclusions, follow_symlinks))

