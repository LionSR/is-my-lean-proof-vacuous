"""Parse and classify Lean ``#print axioms`` output — the kernel-level gold standard.

``#print axioms foo`` reports the transitive axiom closure the kernel actually
used to accept ``foo``. It is the one check that cannot be fooled by source-level
obfuscation: if ``foo`` is proved with a hidden ``sorry`` ten files away, its
closure contains ``sorryAx``; if it leans on a project ``axiom``, that axiom is
named.

Sound, universally-trusted Mathlib axioms::

    propext            Classical.choice            Quot.sound

Everything else is a finding:

* ``sorryAx`` — the proof is incomplete (a ``sorry``/``admit`` is in the closure).
* ``Lean.ofReduceBool`` / ``Lean.ofReduceNat`` — ``native_decide``: the result is
  trusted from compiled code, not kernel-checked.
* any other name — a project-declared ``axiom``/``constant``: the result is
  *assumed*. If a P=NP-shaped axiom appears here, the "theorem" is a restatement.
"""

from __future__ import annotations

import re

from .findings import Finding, Severity

STANDARD_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
SORRY_AXIOMS = frozenset({"sorryAx", "Lean.sorryAx"})
COMPILER_TRUST_AXIOMS = frozenset({"Lean.ofReduceBool", "Lean.ofReduceNat",
                                   "Lean.trustCompiler", "ofReduceBool", "ofReduceNat"})

_DEPENDS_RE = re.compile(r"'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]")
_NODEP_RE = re.compile(r"'([^']+)'\s+does not depend on any axioms")
_UNKNOWN_RE = re.compile(r"unknown (?:identifier|constant) '([^']+)'")


def parse_print_axioms(output: str) -> dict[str, list[str]]:
    """Map each printed target to its axiom list. Missing/unknown targets are omitted here."""
    result: dict[str, list[str]] = {}
    for m in _NODEP_RE.finditer(output):
        result[m.group(1)] = []
    for m in _DEPENDS_RE.finditer(output):
        names = [a.strip() for a in m.group(2).split(",") if a.strip()]
        result[m.group(1)] = names
    return result


def unresolved_targets(output: str) -> list[str]:
    return [m.group(1) for m in _UNKNOWN_RE.finditer(output)]


def classify(axioms: list[str]) -> dict[str, list[str]]:
    sorry = [a for a in axioms if a in SORRY_AXIOMS]
    compiler = [a for a in axioms if a in COMPILER_TRUST_AXIOMS]
    standard = [a for a in axioms if a in STANDARD_AXIOMS]
    custom = [a for a in axioms if a not in STANDARD_AXIOMS
              and a not in SORRY_AXIOMS and a not in COMPILER_TRUST_AXIOMS]
    return {"standard": standard, "sorry": sorry, "compiler_trust": compiler, "custom": custom}


def build_audit(
    per_target: dict[str, list[str]],
    *,
    unresolved: list[str] | None = None,
    ran: bool = True,
    error: str | None = None,
) -> dict:
    unresolved = unresolved or []
    targets = {}
    any_sorry = any_custom = any_compiler = False
    for name, axs in per_target.items():
        c = classify(axs)
        any_sorry = any_sorry or bool(c["sorry"])
        any_custom = any_custom or bool(c["custom"])
        any_compiler = any_compiler or bool(c["compiler_trust"])
        targets[name] = {"axioms": axs, **c,
                         "clean": not (c["sorry"] or c["custom"] or c["compiler_trust"])}
    return {
        "ran": ran,
        "error": error,
        "targets": targets,
        "unresolved": unresolved,
        "any_sorry": any_sorry,
        "any_custom": any_custom,
        "any_compiler_trust": any_compiler,
    }


def findings_from_audit(audit: dict) -> list[Finding]:
    findings: list[Finding] = []
    if not audit.get("ran"):
        findings.append(Finding(
            rule="AX-not-run", severity=Severity.INFO, category="hygiene",
            title="kernel axiom audit did not run",
            detail=audit.get("error") or "The repository could not be built, so `#print axioms` was not evaluated. The static layers ran without it.",
            suggestion="Build the repo (`lake build`) and re-run with the axiom probe for a kernel-level verdict.",
        ))
        return findings

    for name in audit.get("unresolved", []):
        findings.append(Finding(
            rule="AX-unresolved", severity=Severity.LOW, category="hygiene",
            title=f"could not resolve `{name}` for axiom audit",
            detail=f"`#print axioms {name}` reported an unknown identifier; supply a fully-qualified name.",
            decl=name,
        ))

    for name, info in audit.get("targets", {}).items():
        if info["sorry"]:
            findings.append(Finding(
                rule="AX-sorry", severity=Severity.CRITICAL, category="incompleteness",
                title=f"`{name}` depends on `sorryAx` — it is NOT proved",
                detail=(f"The kernel axiom closure of `{name}` contains {info['sorry']}. "
                        "Some proof in its dependency chain is an unfinished `sorry`/`admit`, "
                        "regardless of what the source or paper claims."),
                decl=name, evidence=", ".join(info["axioms"]), confidence=1.0,
                suggestion="This is definitive: the advertised theorem is not established.",
            ))
        if info["custom"]:
            findings.append(Finding(
                rule="AX-custom", severity=Severity.CRITICAL, category="unsoundness",
                title=f"`{name}` depends on custom axioms: {', '.join(info['custom'])}",
                detail=(f"`{name}` was accepted only because of project-declared axioms: "
                        f"{', '.join(info['custom'])}. The result is *assumed*, not derived. If one "
                        "of these axioms restates the claim, the theorem is circular."),
                decl=name, evidence=", ".join(info["axioms"]), confidence=1.0,
                suggestion="Inspect each custom axiom's statement; a sound formalization uses only propext/Classical.choice/Quot.sound.",
            ))
        if info["compiler_trust"]:
            findings.append(Finding(
                rule="AX-compiler", severity=Severity.HIGH, category="unsoundness",
                title=f"`{name}` trusts compiled code ({', '.join(info['compiler_trust'])})",
                detail=(f"`{name}` depends on {', '.join(info['compiler_trust'])} (from "
                        "`native_decide`/`decide`-by-compilation). Correctness rests on the "
                        "compiler, not the kernel."),
                decl=name, evidence=", ".join(info["axioms"]),
                suggestion="Verify the decidability instance is faithful; a wrong @[implemented_by] could make this prove falsehoods.",
            ))
        if info["clean"]:
            findings.append(Finding(
                rule="AX-clean", severity=Severity.INFO, category="hygiene",
                title=f"`{name}` axiom closure is clean",
                detail=f"`{name}` depends only on standard axioms: {', '.join(info['axioms']) or 'none'}. "
                       "(Soundness OK — this does NOT certify the statement is the intended one.)",
                decl=name, evidence=", ".join(info["axioms"]) or "none",
            ))
    return findings
