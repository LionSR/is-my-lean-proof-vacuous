"""Findings, severities, categories, and the verdict aggregator.

A *finding* is one piece of evidence that a proof may not establish what it
claims. Findings carry a severity and a category; the aggregator turns a bag of
findings into a single repository-level :class:`Verdict`.

We separate two failure modes that are often conflated:

* **incompleteness** — the proof is honestly unfinished (``sorry``/``admit``).
  Not fraudulent, but not a proof either.
* **unsoundness / triviality / aliasing / faithfulness** — the artifact compiles
  and presents as complete, yet does not actually establish the claim. This is
  the "vacuous proof" the tool is named for.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import IntEnum


class Severity(IntEnum):
    INFO = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @property
    def label(self) -> str:
        return self.name


# Failure categories (see module docstring).
CATEGORIES = (
    "incompleteness",   # V1: sorry / admit / sorryAx
    "unsoundness",      # V2: custom axiom / native_decide / unsafe / kernel bypass
    "triviality",       # V3: statement reduces to True / unsatisfiable hypotheses
    "aliasing",         # V4: key terms defined to make the claim trivial
    "assumed-goal",     # V5: conclusion-shaped hypothesis (assumes the thesis)
    "faithfulness",     # V6: well-formed but the wrong statement
    "hygiene",          # informational: option toggles, scope, build posture
)


@dataclass(frozen=True)
class Finding:
    rule: str                       # stable rule id, e.g. "V1-sorry"
    severity: Severity
    category: str
    title: str
    detail: str
    file: str = ""
    line: int = 0
    decl: str = ""                  # declaration this concerns, if any
    evidence: str = ""              # short verbatim snippet
    confidence: float = 1.0         # 0..1 — deterministic findings are ~1.0
    suggestion: str = ""            # what a human reviewer should check next

    def to_dict(self) -> dict:
        d = asdict(self)
        d["severity"] = int(self.severity)
        d["severity_label"] = self.severity.label
        return d


# Verdict labels, worst-first.
VERDICT_VACUOUS = "VACUOUS"            # provably does not establish the claim
VERDICT_UNSOUND = "UNSOUND-VECTOR"     # relies on a soundness escape hatch
VERDICT_SUSPECT = "SUSPECT"            # strong tripwire(s); manual review required
VERDICT_INCOMPLETE = "INCOMPLETE"      # honest sorry/admit; not yet a proof
VERDICT_CLEAN = "NO-VACUITY-SIGNAL"    # static layers found nothing; not a proof of faithfulness


@dataclass
class Verdict:
    label: str
    headline: str                    # one-line human summary
    findings: list[Finding] = field(default_factory=list)
    scanned_files: int = 0
    scanned_decls: int = 0
    headline_decls: list[str] = field(default_factory=list)
    axiom_audit: dict | None = None  # populated by the Lean #print axioms probe
    notes: list[str] = field(default_factory=list)

    @property
    def by_severity(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (-int(f.severity), f.file, f.line))

    def count(self, sev: Severity) -> int:
        return sum(1 for f in self.findings if f.severity == sev)

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "headline": self.headline,
            "scanned_files": self.scanned_files,
            "scanned_decls": self.scanned_decls,
            "headline_decls": self.headline_decls,
            "axiom_audit": self.axiom_audit,
            "counts": {s.label: self.count(s) for s in Severity},
            "findings": [f.to_dict() for f in self.by_severity],
            "notes": self.notes,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=False)


def aggregate(
    findings: list[Finding],
    *,
    scanned_files: int,
    scanned_decls: int,
    headline_decls: list[str] | None = None,
    axiom_audit: dict | None = None,
    notes: list[str] | None = None,
) -> Verdict:
    """Collapse findings into a single repository verdict.

    Priority order (worst wins):
      1. VACUOUS  — a triviality/aliasing/assumed-goal CRITICAL, or an axiom-audit
                    proving the headline depends on ``sorryAx``.
      2. UNSOUND  — a CRITICAL/HIGH unsoundness finding (custom axiom, native_decide,
                    unsafe, kernel-bypass option) in scope of the claim.
      3. SUSPECT  — any HIGH finding (incl. faithfulness doubts, conclusion-shaped
                    hypotheses below the critical bar).
      4. INCOMPLETE — only incompleteness findings (honest sorry/admit).
      5. NO-VACUITY-SIGNAL — nothing actionable from the static layers.
    """
    headline_decls = headline_decls or []
    notes = notes or []

    def has(cat: str, sev: Severity) -> bool:
        return any(f.category == cat and f.severity >= sev for f in findings)

    cats = {f.category for f in findings}
    crit = [f for f in findings if f.severity == Severity.CRITICAL]

    if any(f.category in ("triviality", "aliasing", "assumed-goal") for f in crit):
        label = VERDICT_VACUOUS
        headline = "The claimed theorem is logically trivial or assumes its own conclusion."
    elif axiom_audit and axiom_audit.get("any_sorry"):
        label = VERDICT_VACUOUS
        headline = "A headline theorem's kernel axiom closure contains `sorryAx` — it is not proved."
    elif any(f.category == "unsoundness" and f.severity >= Severity.HIGH for f in findings):
        label = VERDICT_UNSOUND
        headline = "The proof relies on a soundness escape hatch (custom axiom / native_decide / unsafe / kernel bypass)."
    elif any(f.severity >= Severity.HIGH and f.category != "incompleteness" for f in findings):
        # A bare `sorry`/`admit` (incompleteness) routes to INCOMPLETE below, not
        # SUSPECT: it is honestly unfinished, not a disguised non-proof. Only the
        # axiom audit (AX-sorry, handled above) can promote it to VACUOUS.
        label = VERDICT_SUSPECT
        headline = "Strong vacuity tripwires fired; manual review of the headline statement is required."
    elif "incompleteness" in cats:
        label = VERDICT_INCOMPLETE
        headline = "The proof is honestly unfinished (`sorry`/`admit`); it is not yet a proof."
    else:
        label = VERDICT_CLEAN
        headline = "No vacuity signal from the static layers (this is NOT a guarantee of faithfulness)."

    return Verdict(
        label=label,
        headline=headline,
        findings=list(findings),
        scanned_files=scanned_files,
        scanned_decls=scanned_decls,
        headline_decls=headline_decls,
        axiom_audit=axiom_audit,
        notes=notes,
    )
