"""Top-level static scan: parse a repo, run every Layer-1 analyzer, aggregate."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

from .aliasing import analyze_declarations
from .axioms import findings_from_audit
from .bridges import analyze_bridges
from .findings import Finding, Severity, Verdict, aggregate
from .headline import claim_identifiers, complexity_context, find_headline_decls, qualified_name
from .leanlex import Decl, mask_noncode, parse_decls, read_lean_files
from .tokens import scan_tokens
from .triviality import _conclusion_after_arrows, analyze_triviality

_AUTOIMPL_RE = re.compile(r"set_option\s+(?:relaxedAutoImplicit|autoImplicit)\s+true")
_EQ_CORE_RE = re.compile(r"^([A-Za-z_][\w.']*)\s*(=|↔|⊆|⊂)\s*([A-Za-z_][\w.']*)$")
_DEFINING_KINDS = {"def", "abbrev", "structure", "inductive", "class",
                   "axiom", "constant", "opaque", "instance"}


def autoimplicit_findings(headline_decls, all_decls, file_texts) -> list[Finding]:
    """Catch the autoImplicit trap: a headline `A = B` whose sides are undefined.

    With ``autoImplicit true``, an undefined capitalised name in a statement becomes
    a fresh implicit ∀-variable, so ``theorem p_eq_np : ComplexityP = ComplexityNP``
    is silently generalised over abstract names and says nothing about the real
    classes. We flag only the narrow, high-confidence case: a headline equality /
    iff / subset of two bare identifiers, in a file with autoImplicit on, where a
    side is defined nowhere in the repository.
    """
    defined = {d.name.split(".")[-1] for d in all_decls if d.name}
    ai_files = {f for f, t in file_texts.items() if _AUTOIMPL_RE.search(mask_noncode(t))}
    out: list[Finding] = []
    for d in headline_decls:
        if d.file not in ai_files:
            continue
        concl = _conclusion_after_arrows(d.type_text).strip().strip("()").strip()
        m = _EQ_CORE_RE.match(concl)
        if not m:
            continue
        lhs, op, rhs = m.group(1), m.group(2), m.group(3)
        undef = [x for x in (lhs, rhs)
                 if x.split(".")[-1] not in defined and x[:1].isupper()]
        if undef:
            out.append(Finding(
                rule="V6-autoimplicit-undef", severity=Severity.HIGH, category="faithfulness",
                title=f"`{d.name}` states `{concl}` but {undef} are undefined under autoImplicit",
                detail=(f"The headline `{d.name}` is `{concl}`, yet {undef} are not defined anywhere "
                        "in the repository. With `autoImplicit true` they become silent implicit "
                        "∀-variables, so the statement is generalised over abstract names rather than "
                        "asserting anything about the intended objects."),
                file=d.file, line=d.line, decl=d.name, evidence=concl[:120], confidence=0.8,
                suggestion="Confirm every identifier in the headline resolves to a real definition; an undefined name under autoImplicit silently weakens or empties the claim.",
            ))
    return out


def _matches(rel: str, patterns: list[str]) -> bool:
    """A path matches if any pattern is a path-prefix or an fnmatch glob of it."""
    for pat in patterns:
        p = pat.rstrip("/")
        if rel == p or rel.startswith(p + "/") or fnmatch.fnmatch(rel, pat) \
                or fnmatch.fnmatch(rel, pat + "/*") or p in rel.split("/"):
            return True
    return False


def scan_repo(
    root: Path,
    *,
    theorem_names: list[str] | None = None,
    axiom_audit: dict | None = None,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
) -> Verdict:
    """Statically scan a Lean repo (or a file).

    ``include`` restricts the scan to the given subpaths/globs (relative to ``root``);
    ``exclude`` drops matching subpaths. This lets a user check only part of a large
    codebase (e.g. ``--include MembershipProject/Core`` or ``--exclude Backup``).
    """
    root = Path(root)
    files = read_lean_files(root) if root.is_dir() else [root]
    if (include or exclude) and root.is_dir():
        filtered = []
        for f in files:
            rel = str(f.relative_to(root))
            if include and not _matches(rel, include):
                continue
            if exclude and _matches(rel, exclude):
                continue
            filtered.append(f)
        files = filtered
    all_decls: list[Decl] = []
    findings: list[Finding] = []
    file_texts: dict[str, str] = {}

    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = str(f.relative_to(root)) if root.is_dir() else f.name
        file_texts[rel] = text
        findings.extend(scan_tokens(text, file=rel))
        all_decls.extend(parse_decls(text, file=rel))

    headline_decls = find_headline_decls(all_decls, names=theorem_names)
    claim_idents = claim_identifiers(headline_decls)
    cplx = complexity_context(headline_decls)

    findings.extend(analyze_declarations(all_decls, claim_idents, complexity_context=cplx))
    findings.extend(analyze_triviality(all_decls, claim_idents))
    findings.extend(analyze_bridges(all_decls, claim_idents, complexity_context=cplx))
    findings.extend(autoimplicit_findings(headline_decls, all_decls, file_texts))

    notes: list[str] = []
    if axiom_audit is not None:
        findings.extend(findings_from_audit(axiom_audit))
    else:
        notes.append("Kernel axiom audit (#print axioms) was not run — static layers only. "
                     "Run `scripts/lean_axiom_probe.py` for the definitive kernel verdict.")

    if not headline_decls:
        notes.append("No headline theorem auto-detected; pass --theorem NAME to focus the verdict. "
                     "Findings below cover all declarations.")

    hl_names = []
    for d in headline_decls:
        try:
            hl_names.append(qualified_name(d, file_texts.get(d.file, "")))
        except Exception:
            hl_names.append(d.name)

    return aggregate(
        findings,
        scanned_files=len(files),
        scanned_decls=len(all_decls),
        headline_decls=hl_names,
        axiom_audit=axiom_audit,
        notes=notes,
    )
