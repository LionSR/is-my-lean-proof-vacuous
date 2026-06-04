"""Top-level static scan: parse a repo, run every Layer-1 analyzer, aggregate."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import replace
from pathlib import Path

from .aliasing import analyze_declarations
from .axioms import findings_from_audit
from .findings import Finding, Severity, Verdict, aggregate
from .headline import claim_identifiers, complexity_context, find_headline_decls, qualified_name
from .leanlex import Decl, conclusion_after_arrows, mask_noncode, parse_decls, read_lean_files
from .resolve import collect_def_bodies
from .texsource import tex_summary
from .tokens import scan_tokens

_AUTOIMPL_RE = re.compile(r"set_option\s+(?:relaxedAutoImplicit|autoImplicit)\s+true")
_EQ_CORE_RE = re.compile(r"^([A-Za-z_][\w.']*)\s*(=|↔|⊆|⊂)\s*([A-Za-z_][\w.']*)$")

# Structural *observations* (a def unfolds to True/an alias; an undefined headline name;
# an unconstructed laundered class). These are leads for the agent, not verdicts: the
# deterministic verdict asserts only kernel + keyword facts. They are surfaced as facts
# in the brief (scripts/lean_facts.py / make_brief.py) and recorded here at INFO.
_ADVISORY_RULES = frozenset({
    "V4-alias", "V4-trivial-def", "V4-alias-indirect", "V4-opaque",
    "V6-autoimplicit-undef", "V2-class-laundering",
})


def _demote_observations(findings: list[Finding]) -> list[Finding]:
    return [replace(f, severity=Severity.INFO, category="observation")
            if f.rule in _ADVISORY_RULES else f
            for f in findings]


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
        concl = conclusion_after_arrows(d.type_text).strip().strip("()").strip()
        m = _EQ_CORE_RE.match(concl)
        if not m:
            continue
        lhs, rhs = m.group(1), m.group(3)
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


def class_laundering_findings(headline_decls, all_decls, file_texts) -> list[Finding]:
    """Catch a crux laundered into a typeclass and pulled in via an instance binder.

    ``theorem foo [inst : Oracle] : Hard := inst.certificate`` assumes ``Hard`` as a
    field of ``Oracle`` and projects it back out. If no instance of that class is ever
    constructed in the repo, the result rests on an unconstructed assumption — as
    hollow as an ``axiom``, but invisible to the token/axiom layers.
    """
    classlike = {d.name.split(".")[-1] for d in all_decls if d.kind in ("class", "structure")}
    constructed = set()
    for d in all_decls:
        if d.kind == "instance":
            # `instance : C` / `instance foo : C` — record the class it builds
            for tok in re.findall(r"[A-Za-z_][\w'.]*", d.type_text):
                constructed.add(tok.split(".")[-1])
        # explicit `inferInstance`/`⟨...⟩` constructions are hard to track; we stay
        # conservative and only fire when NO instance decl mentions the class.
    out: list[Finding] = []
    for d in headline_decls:
        proj_binders = [b for b in d.binders if b.delimiter in ("[", "⦃")]
        for b in proj_binders:
            cls = next((tok.split(".")[-1] for tok in re.findall(r"[A-Za-z_][\w'.]*", b.type_text)
                        if tok.split(".")[-1] in classlike), None)
            if not cls or cls in constructed:
                continue
            # does the proof project a field out of this instance binder?
            inst_names = set(b.names) or {cls}
            body = d.value_text
            projects = any(re.search(rf"\b{re.escape(n)}\.", body) for n in inst_names) \
                or f"{cls}." in body
            if projects or not d.value_text.strip():
                out.append(Finding(
                    rule="V2-class-laundering", severity=Severity.HIGH, category="unsoundness",
                    title=f"`{d.name}` rests on an unconstructed typeclass `{cls}`",
                    detail=(f"The headline takes an instance binder of `{cls}` (a locally-declared "
                            f"class/structure) and its proof projects a field out of it, yet no `instance` "
                            f"of `{cls}` is constructed in the repository. The crux is assumed as a class "
                            "field — an axiom in disguise."),
                    file=d.file, line=d.line, decl=d.name, evidence=f"[... : {cls}] ... := {d.value_text[:60]}",
                    confidence=0.65,
                    suggestion=f"Check whether any `instance : {cls}` is ever built; if not, the result is conditional on an unprovided assumption.",
                ))
                break
    return out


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
    def_bodies = collect_def_bodies(all_decls)

    # The deterministic layer reports only FACTS and CERTAIN signals: token hazards
    # (sorry/axiom/native_decide), literal aliasing (def X := True / def NP := P),
    # the autoImplicit trap, an unconstructed laundered typeclass, and the kernel
    # axiom closure. Triviality, bridge/assumed-goal, and source-faithfulness are
    # judgement calls — the agent decides those (Layer 2/3) from the facts brief
    # (scripts/lean_facts.py), not from regex/lexical heuristics here.
    findings.extend(analyze_declarations(all_decls, claim_idents, complexity_context=cplx,
                                         def_bodies=def_bodies))
    findings.extend(autoimplicit_findings(headline_decls, all_decls, file_texts))
    findings.extend(class_laundering_findings(headline_decls, all_decls, file_texts))

    notes: list[str] = []
    if axiom_audit is not None:
        findings.extend(findings_from_audit(axiom_audit))
    else:
        notes.append("Kernel axiom audit (#print axioms) was not run — static layers only. "
                     "Run `scripts/lean_axiom_probe.py` for the definitive kernel verdict.")

    if not headline_decls:
        notes.append("No headline theorem auto-detected; pass --theorem NAME to focus the verdict. "
                     "Findings below cover all declarations.")

    if root.is_dir():
        tex = tex_summary(root)
        if tex["sources"]:
            notes.append(
                f"LaTeX source detected ({len(tex['sources'])} files, {len(tex['statements'])} "
                "theorem environments) — this is the source of truth for what each theorem "
                "claims. Compare every Lean statement's hypotheses against the LaTeX (run "
                "`scripts/tex_lean_compare.py`): the Lean must not add hypotheses the paper lacks "
                "nor weaken the conclusion.")

    hl_names = []
    for d in headline_decls:
        try:
            hl_names.append(qualified_name(d, file_texts.get(d.file, "")))
        except Exception:
            hl_names.append(d.name)

    return aggregate(
        _demote_observations(findings),
        scanned_files=len(files),
        scanned_decls=len(all_decls),
        headline_decls=hl_names,
        axiom_audit=axiom_audit,
        notes=notes,
    )
