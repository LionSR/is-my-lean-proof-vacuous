"""vacuity — deterministic detectors for vacuous Lean proofs.

Layer 1 (this package) is source/kernel analysis with no LLM in the loop:
forbidden-token scan, definitional-aliasing & triviality checks, conclusion-shaped
hypothesis detection, and a classifier for ``#print axioms`` output. The agentic
faithfulness review (Layer 2) lives in the skill, not here.
"""

from __future__ import annotations

from .findings import (
    Finding,
    Severity,
    Verdict,
    aggregate,
    VERDICT_VACUOUS,
    VERDICT_UNSOUND,
    VERDICT_SUSPECT,
    VERDICT_INCOMPLETE,
    VERDICT_CLEAN,
)
from .scan import scan_repo

__version__ = "0.1.0"
__all__ = [
    "Finding", "Severity", "Verdict", "aggregate", "scan_repo",
    "VERDICT_VACUOUS", "VERDICT_UNSOUND", "VERDICT_SUSPECT",
    "VERDICT_INCOMPLETE", "VERDICT_CLEAN", "__version__",
]
