"""Top-level static scan: parse a repo, run every Layer-1 analyzer, aggregate."""

from __future__ import annotations

import fnmatch
from pathlib import Path

from .aliasing import analyze_declarations
from .axioms import findings_from_audit
from .bridges import analyze_bridges
from .findings import Finding, Verdict, aggregate
from .headline import claim_identifiers, complexity_context, find_headline_decls, qualified_name
from .leanlex import Decl, parse_decls, read_lean_files
from .tokens import scan_tokens
from .triviality import analyze_triviality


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
