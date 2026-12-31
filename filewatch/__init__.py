"""Core scanning and baseline comparison for FileWatch."""

from .baseline import Baseline, create_baseline
from .compare import ChangeEvent, compare_baseline
from .discovery import ScanResult, scan

__all__ = [
    "Baseline",
    "ChangeEvent",
    "ScanResult",
    "compare_baseline",
    "create_baseline",
    "scan",
]

