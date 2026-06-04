"""vacuity — deterministic detectors for vacuous Lean proofs.

Layer 1 (this package) reports only FACTS and certain signals, with no LLM in the
loop: a forbidden-token scan, literal definitional aliasing (``def NP := P`` /
``def X := True``), the autoImplicit trap, an unconstructed laundered typeclass, and
a classifier for ``#print axioms`` output. Judgement calls — triviality, bridge /
assumed-goal, and faithfulness — are left to the agent (Layer 2/3) over the facts
brief (``scripts/lean_facts.py``), not decided by heuristics here.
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
