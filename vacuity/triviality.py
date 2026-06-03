"""Statement-level triviality and assumed-goal detection (static).

Four heuristics over parsed theorem/lemma headers:

* **trivial conclusion** — the goal reduces to ``True`` or is ``x = x`` (provable
  by ``rfl``); a ``rfl``/``trivial`` proof of a headline equality means the two
  sides were made definitionally equal.
* **exact-hypothesis proof** — the proof term is just one of the hypotheses, so
  the theorem is ``(h : C) → C``: content-free.
* **unsatisfiable hypothesis** — a hypothesis is syntactically false (``False``,
  ``0 = 1``, ``x ≠ x`` …), making the whole implication *vacuously* true. This is
  the literal logical meaning of a "vacuous proof".
* **conclusion-shaped hypothesis (A1)** — a hypothesis whose salient tokens cover
  the conclusion's, i.e. the theorem assumes (a paraphrase of) its own thesis.
  Ported from the user's ``audit_conclusion_shaped_hypotheses.py``.

All heuristics are conservative tripwires for human review, not a Lean kernel.
"""

from __future__ import annotations

import re

from .findings import Finding, Severity
from .leanlex import Decl, find_top_level_char, find_top_level_token

_THEOREMISH = {"theorem", "lemma", "example"}

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.'?]*")
_STOPLIST = frozenset({
    "by", "fun", "if", "then", "else", "let", "match", "with", "do",
    "Prop", "Sort", "Type", "True", "False", "rfl", "trivial",
    "and", "or", "not", "exact", "intro", "intros", "apply",
})

# trivial conclusion cores
_TRIVIAL_PROPS = {"True", "⊤"}

# unsatisfiable-hypothesis patterns (conservative)
_NUM = r"\(?\s*-?\d+\s*(?::\s*[^)]+)?\)?"  # 0, (1 : ℕ), -3
_FALSE_EQ_RE = re.compile(rf"^{_NUM}\s*=\s*{_NUM}$")
_NEQ_SELF_RE = re.compile(r"^(.+?)\s*(?:≠|!=)\s*(.+?)$")
_LT_SELF_RE = re.compile(r"^(.+?)\s*<\s*(.+?)$")


def _strip_foralls(text: str) -> str:
    """Strip leading ∀/`forall` binder prefixes from a conclusion."""
    s = text.strip()
    for _ in range(12):
        s = s.strip()
        if s.startswith("∀") or re.match(r"^forall\b", s):
            comma = find_top_level_char(s, ",")
            if comma is None:
                break
            s = s[comma + 1:]
            continue
        break
    return s.strip()


def _conclusion_after_arrows(text: str) -> str:
    """Return the final codomain after stripping leading hypothesis arrows."""
    s = _strip_foralls(text)
    for _ in range(20):
        s = s.strip()
        arrow = find_top_level_token(s, "→")
        if arrow is None:
            arrow2 = find_top_level_token(s, "->")
            if arrow2 is None:
                break
            s = s[arrow2 + 2:]
            continue
        s = s[arrow + len("→"):]
    return s.strip()


def _num_value(tok: str) -> int | None:
    m = re.match(r"^\(?\s*(-?\d+)", tok.strip())
    return int(m.group(1)) if m else None


def _is_unsatisfiable_prop(t: str) -> tuple[bool, str]:
    """Heuristic: is the proposition ``t`` constant-false?"""
    s = t.strip().strip("()").strip()
    if s in ("False", "⊥"):
        return True, "literally `False`"
    # distinct numeric literals equated
    m = re.match(r"^(.+?)=(.+?)$", s)
    if m and "=" not in m.group(1) and "↔" not in s:
        lhs, rhs = m.group(1).strip(), m.group(2).strip()
        lv, rv = _num_value(lhs), _num_value(rhs)
        if lv is not None and rv is not None and lv != rv:
            return True, f"`{lhs} = {rhs}` equates distinct literals"
    # x ≠ x
    mn = _NEQ_SELF_RE.match(s)
    if mn and mn.group(1).strip() == mn.group(2).strip() and mn.group(1).strip():
        return True, f"`{s}` is `x ≠ x`"
    # n < n  or  n < 0 (for ℕ this is false, but we only flag n < n syntactically)
    ml = _LT_SELF_RE.match(s)
    if ml and ml.group(1).strip() == ml.group(2).strip() and ml.group(1).strip():
        return True, f"`{s}` is `x < x`"
    return False, ""


def _looks_propositional(t: str) -> bool:
    return any(sym in t for sym in ("=", "≠", "<", "≤", ">", "≥", "→", "↔", "∃", "∀", "∈", "∉")) \
        or t.strip() in ("True", "False", "⊤", "⊥") \
        or bool(re.match(r"^[A-Z]", t.strip()))


def salient_tokens(text: str) -> set[str]:
    out: set[str] = set()
    for tok in _TOKEN_RE.findall(text):
        if tok in _STOPLIST or len(tok) == 1:
            continue
        if tok.startswith("h") and len(tok) > 1 and tok[1].isupper():
            continue
        out.add(tok)
    return out


def _proof_is_exact_hyp(decl: Decl) -> str | None:
    """If the proof term is just a hypothesis name, return that name."""
    v = decl.value_text.strip()
    # strip a leading `by exact `
    m = re.match(r"^by\s+exact\s+([A-Za-z_][\w.'!]*)\s*$", v)
    if m:
        cand = m.group(1)
    elif re.match(r"^[A-Za-z_][\w.'!]*$", v):
        cand = v
    else:
        return None
    hyp_names = {n for b in decl.binders if b.delimiter == "(" for n in b.names}
    return cand if cand in hyp_names else None


def analyze_triviality(
    decls: list[Decl],
    claim_idents: set[str],
    *,
    min_coverage: float = 0.6,
    min_common: int = 3,
) -> list[Finding]:
    findings: list[Finding] = []
    for d in decls:
        if d.kind not in _THEOREMISH:
            continue
        headline = bool(claim_idents & salient_tokens(d.type_text))
        # Headline trivialities are damning (CRITICAL); a lone trivial helper lemma
        # elsewhere is a smell worth surfacing but should not, by itself, condemn a
        # large genuine repository — hence MEDIUM off the headline.
        loc_sev_crit = Severity.CRITICAL if headline else Severity.MEDIUM
        concl = _conclusion_after_arrows(d.type_text)
        concl_core = concl.strip().strip("()").strip()

        # 1. trivial conclusion
        if concl_core in _TRIVIAL_PROPS:
            findings.append(Finding(
                rule="V3-trivial-concl", severity=loc_sev_crit, category="triviality",
                title=f"`{d.kind} {d.name}` concludes `{concl_core}`",
                detail=f"The goal of `{d.name}` is `{concl_core}` — logically trivial regardless of the hypotheses.",
                file=d.file, line=d.line, decl=d.name, evidence=d.type_text[:160],
                suggestion="A claim of substance cannot reduce to `True`.",
            ))
        else:
            # x = x  (syntactic) -> rfl-trivial
            eq = re.match(r"^(.+?)=(.+)$", concl_core)
            if eq and "↔" not in concl_core and find_top_level_token(concl_core, "→") is None:
                lhs, rhs = eq.group(1).strip(), eq.group(2).strip()
                if lhs and lhs == rhs:
                    findings.append(Finding(
                        rule="V3-refl-concl", severity=loc_sev_crit, category="triviality",
                        title=f"`{d.kind} {d.name}` concludes a reflexive equality",
                        detail=f"The goal `{lhs} = {rhs}` has identical sides — provable by `rfl`, says nothing.",
                        file=d.file, line=d.line, decl=d.name, evidence=concl_core[:160],
                    ))

        # 2. proof is exactly a hypothesis
        exact_hyp = _proof_is_exact_hyp(d)
        if exact_hyp is not None:
            findings.append(Finding(
                rule="V5-exact-hyp", severity=loc_sev_crit, category="assumed-goal",
                title=f"`{d.kind} {d.name}` is proved by returning hypothesis `{exact_hyp}`",
                detail=f"The proof is `exact {exact_hyp}`, so the theorem is `({exact_hyp} : C) → C` — it assumes its conclusion.",
                file=d.file, line=d.line, decl=d.name, evidence=f":= {d.value_text[:80]}",
                suggestion="Check whether the hypothesis is (a paraphrase of) the headline claim itself.",
            ))

        # 3. unsatisfiable hypothesis -> vacuous implication
        #    (conclusion-shaped / bridge / extra-hypothesis detection lives in
        #    bridges.py, which generalises the A1 existential case.)
        for b in d.binders:
            if b.delimiter != "(":
                continue
            bt = b.type_text.strip()
            if not _looks_propositional(bt):
                continue
            bad, why = _is_unsatisfiable_prop(bt)
            if bad:
                findings.append(Finding(
                    rule="V3-false-hyp", severity=loc_sev_crit, category="triviality",
                    title=f"`{d.kind} {d.name}` has an unsatisfiable hypothesis",
                    detail=f"Hypothesis `{b.name} : {bt[:80]}` is constant-false ({why}); the implication is *vacuously* true.",
                    file=d.file, line=b.line, decl=d.name, evidence=f"({b.name} : {bt[:80]})",
                    suggestion="A theorem whose premise can never hold proves nothing about reality.",
                ))
    return findings
