"""Declaration-level vacuity: custom axioms, `opaque`, and definitional aliasing.

These are the tricks that make a *compiling* statement say nothing:

* ``axiom``/``constant`` — the claim (or a load-bearing lemma) is *assumed*, not
  proved. ``axiom p_eq_np : P = NP`` is the purest fake.
* ``opaque foo : T`` — gives ``foo`` a value the kernel refuses to unfold, so a
  statement about ``foo`` may be impossible to contradict (or trivially true).
* aliasing — ``def NP := P`` / ``abbrev NP := P`` makes ``P = NP`` hold by
  ``rfl``; ``def InNP _ := True`` / ``def P := Set.univ`` make membership trivial.
"""

from __future__ import annotations

import re

from .findings import Finding, Severity
from .leanlex import Decl
from .resolve import resolve_core

# RHS cores that make a definition contentless.
_TRIVIAL_TRUE = {"True", "true", "⊤", "trivial", "Unit", "PUnit", "PUnit.unit", "()"}
_TRIVIAL_UNIV = {"Set.univ", "univ", "⊤", "Finset.univ"}
_TRIVIAL_EMPTY = {"∅", "False", "false", "Set.empty", "⊥", "Empty", "PEmpty"}
_IDENT_RE = re.compile(r"^[A-Za-z_][\w.'!]*$")
_LAMBDA_HEAD_RE = re.compile(r"^\s*(fun|λ)\b")


def _value_core(value_text: str) -> str:
    """Strip lambda heads and outer parens to get the essential RHS expression."""
    s = value_text.strip()
    # Peel `fun ... =>` / `λ ... =>` / `... ↦` lambda heads.
    for _ in range(8):
        s = s.strip()
        if _LAMBDA_HEAD_RE.match(s):
            arrow = s.find("=>")
            if arrow == -1:
                break
            s = s[arrow + 2:].strip()
            continue
        if s.startswith("(") and s.endswith(")"):
            s = s[1:-1].strip()
            continue
        break
    return s.strip()


def _is_headline_ident(name: str, claim_idents: set[str], complexity_context: bool) -> bool:
    base = name.split(".")[-1]
    if base in claim_idents or name in claim_idents:
        return True
    # The built-in complexity-name heuristics only fire when the repo actually makes
    # a complexity claim — otherwise ``P`` (a point/polynomial) would over-flag.
    if not complexity_context:
        return False
    if base in {"P", "NP", "PSPACE", "EXP", "EXPTIME", "coNP", "BPP", "PH", "NL"}:
        return True
    low = base.lower()
    return any(k in low for k in ("polytime", "polynomialtime", "innp", "complexity"))


_GOAL_REL = ("=", "↔", "⊆", "⊂", "≃", "≅")


def _states_goal(axiom_type: str, axiom_name: str, claim_idents: set[str]) -> bool:
    """Symmetric, claim-driven: does the axiom relate two claim identifiers (any order)?"""
    if re.search(r"(?i)\bp[_ ]?(eq|equals|=|ne)[_ ]?np\b", axiom_name or ""):
        return True
    if not any(rel in axiom_type for rel in _GOAL_REL):
        return False
    toks = set(re.findall(r"[A-Za-z_][\w.'!]*", axiom_type))
    hit = {c for c in claim_idents if c in toks and len(c) > 1}
    # the canonical P=NP shape, or any two distinct claim identifiers related
    has_pnp = ("NP" in toks) and bool(re.search(r"\bP\b", axiom_type))
    return has_pnp or len(hit) >= 2


def _is_contentful_body(nf: str) -> bool:
    """A normal form is contentful if it is not a sorry/trivial/opaque placeholder."""
    s = nf.strip()
    if not s or len(s) < 3:
        return False
    if re.search(r"\b(sorry|admit|sorryAx)\b", s):
        return False
    low = s.lstrip("(").strip()
    if low in _TRIVIAL_TRUE or low in _TRIVIAL_UNIV or low in _TRIVIAL_EMPTY:
        return False
    if re.match(r"^(by\s+sorry|by\s+admit|Classical\.(choice|arbitrary)|default|0|1)\b", low):
        return False
    return True


def _indirect_alias_findings(decls, claim_idents, complexity_context, def_bodies) -> list[Finding]:
    """Two headline-ident defs that reduce to the same normal form are an alias.

    Catches the indirection that defeats bare-``def NP := P`` matching, e.g.
    ``def P := ClassUpTo polyCode`` / ``def NP := ClassUpTo npCode`` with
    ``def npCode := polyCode`` — both normalise to ``ClassUpTo polyCode``.
    """
    norms = {}
    for d in decls:
        if d.kind not in ("def", "abbrev") or not d.name or not d.has_value:
            continue
        if not _is_headline_ident(d.name, claim_idents, complexity_context):
            continue
        core = _value_core(d.value_text)
        if _IDENT_RE.match(core):
            continue  # bare-ident aliases are handled by V4-alias
        nf = resolve_core(core, def_bodies)
        # Two `:= by sorry` (or trivial/opaque) stubs share a normal form but are
        # UNFINISHED, not aliased — that is incompleteness (V1-sorry), not vacuity.
        # Require a contentful normal form before claiming a definitional collapse.
        if not _is_contentful_body(nf):
            continue
        norms[d.name] = (d, nf)
    out, names, seen = [], list(norms), set()
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d1, n1 = norms[names[i]]
            d2, n2 = norms[names[j]]
            if n1 and n1 == n2 and (names[i], names[j]) not in seen:
                seen.add((names[i], names[j]))
                # Collapsing two *claim* classes (P=NP-style) is CRITICAL vacuity;
                # two ordinary helpers sharing a normal form is just duplicate code
                # (a MEDIUM smell), not a vacuous proof.
                sev = Severity.CRITICAL if complexity_context else Severity.MEDIUM
                out.append(Finding(
                    rule="V4-alias-indirect", severity=sev, category="aliasing",
                    title=f"`{d1.name}` and `{d2.name}` are definitionally identical",
                    detail=(f"`{d1.name}` and `{d2.name}` both reduce to `{n1[:80]}` after unfolding "
                            "local definitions"
                            + ("; the two claim classes are the same object, so any claim relating them holds by `rfl`."
                               if complexity_context else " (duplicate definition — a code smell, not necessarily vacuity).")),
                    file=d2.file, line=d2.line, decl=d2.name,
                    evidence=f"{d1.name} ≡ {d2.name} ≡ {n1[:60]}",
                    suggestion="Distinct claim terms must have genuinely different definitions; an indirect alias is a definitional collapse.",
                ))
    return out


def analyze_declarations(
    decls: list[Decl], claim_idents: set[str], *, complexity_context: bool = False,
    def_bodies: dict | None = None,
) -> list[Finding]:
    findings: list[Finding] = []
    def_targets: dict[str, Decl] = {}

    for d in decls:
        if d.kind in ("def", "abbrev") and d.name:
            def_targets[d.name] = def_targets.get(d.name, d)

    findings.extend(_indirect_alias_findings(decls, claim_idents, complexity_context, def_bodies or {}))

    for d in decls:
        loc = f"{d.file}:{d.line}"
        headline = _is_headline_ident(d.name, claim_idents, complexity_context) if d.name else False

        # --- custom axioms / constants -------------------------------------
        if d.kind in ("axiom", "constant"):
            tt = d.type_text.strip()
            # Does the axiom *state the goal*? Symmetric & claim-driven, so `NP = P`
            # grades the same as `P = NP`.
            states_goal = _states_goal(tt, d.name, claim_idents)
            sev = Severity.CRITICAL if (states_goal or headline) else Severity.HIGH
            findings.append(Finding(
                rule="V2-axiom", severity=sev, category="unsoundness",
                title=f"custom `{d.kind} {d.name}` introduces an unproved assumption",
                detail=(f"`{d.kind} {d.name} : {tt[:160]}` is an ambient assumption, not a theorem."
                        + (" Its statement matches the headline claim — the result is essentially assumed."
                           if states_goal else "")),
                file=d.file, line=d.line, decl=d.name, evidence=f"{d.kind} {d.name} : {tt[:120]}",
                confidence=1.0,
                suggestion="Run the axiom audit (`#print axioms`) to see whether the headline theorem depends on this axiom.",
            ))
            continue

        # --- opaque definitions --------------------------------------------
        if d.kind == "opaque":
            sev = Severity.HIGH if headline else Severity.MEDIUM
            findings.append(Finding(
                rule="V4-opaque", severity=sev, category="aliasing" if headline else "hygiene",
                title=f"`opaque {d.name}` hides its definition from the kernel",
                detail=(f"`opaque {d.name} : {d.type_text[:120]}` cannot be unfolded; statements about it may be "
                        "impossible to refute (or trivially true)."
                        + (" This is a headline term." if headline else "")),
                file=d.file, line=d.line, decl=d.name,
                suggestion="A faithful definition should be a transparent `def`. Verify the statement is not vacuous because the term is unfoldable-free.",
            ))
            continue

        # --- definitional aliasing & trivial bodies ------------------------
        if d.kind in ("def", "abbrev") and d.has_value:
            core = _value_core(d.value_text)
            base_name = d.name.split(".")[-1]

            # trivial body (checked first: `Set.univ`/`True`/`∅` also match the ident regex)
            if core in _TRIVIAL_TRUE or core in _TRIVIAL_UNIV or core in _TRIVIAL_EMPTY:
                flavour = ("everything (`True`/`univ`)" if core in (_TRIVIAL_TRUE | _TRIVIAL_UNIV)
                           else "nothing (`False`/`∅`)")
                sev = Severity.CRITICAL if headline else Severity.MEDIUM
                findings.append(Finding(
                    rule="V4-trivial-def", severity=sev,
                    category="aliasing" if headline else "hygiene",
                    title=f"`{d.name}` is defined as {flavour}",
                    detail=(f"`{d.kind} {d.name} := {core}` ignores its inputs and collapses to {flavour}; "
                            "any membership/equality statement about it is trivial."
                            + (" This is a headline term." if headline else "")),
                    file=d.file, line=d.line, decl=d.name, evidence=f"{d.kind} {d.name} := {d.value_text[:80]}",
                    suggestion="A real complexity class is neither all languages nor none; check the definition tracks a polynomial bound on a real machine model.",
                ))
            # alias: `def NP := P` where RHS is a bare identifier naming another def.
            # A dotted RHS that is NOT a known local definition is a projection /
            # field access / library call (`foo.choose`, `Units.mk0 …`), not a
            # definitional alias — skip it.
            elif (_IDENT_RE.match(core) and core != d.name and core.split(".")[-1] != base_name
                  and ("." not in core or core in (def_bodies or {}))):
                rhs_base = core.split(".")[-1]
                both_headline = headline and _is_headline_ident(core, claim_idents, complexity_context)
                if both_headline:
                    findings.append(Finding(
                        rule="V4-alias", severity=Severity.CRITICAL, category="aliasing",
                        title=f"`{d.kind} {d.name} := {core}` aliases two headline terms",
                        detail=f"Defining `{d.name}` to be `{core}` makes any claim relating them (e.g. `{d.name} = {core}`) hold by `rfl`.",
                        file=d.file, line=d.line, decl=d.name, evidence=f"{d.kind} {d.name} := {core}",
                        suggestion="The two classes must have independent definitions; an alias is a definitional collapse.",
                    ))
                elif headline or rhs_base in {"P", "NP"}:
                    findings.append(Finding(
                        rule="V4-alias-weak", severity=Severity.MEDIUM, category="aliasing",
                        title=f"`{d.name}` is defined as an alias of `{core}`",
                        detail=f"`{d.kind} {d.name} := {core}` — verify this aliasing does not trivialise the headline.",
                        file=d.file, line=d.line, decl=d.name, evidence=f"{d.kind} {d.name} := {core}",
                    ))
    return findings
