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
from .resolve import normalize_through_notation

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
_NEQ_SELF_RE = re.compile(r"^(.+?)\s*(?:≠|!=)\s*(.+?)$")
_LT_SELF_RE = re.compile(r"^(.+?)\s*<\s*(.+?)$")
_FORALL_RE = re.compile(r"^forall\b")
_NUM_VALUE_RE = re.compile(r"\(?\s*(-?\d+)\s*(?::\s*[^)]+)?\)?")  # a pure numeral (opt. ascription)
_BARE_IDENT_RE = re.compile(r"^[A-Za-z_][\w.'!]*$")


def _strip_foralls(text: str) -> str:
    """Strip leading ∀/`forall` binder prefixes from a conclusion."""
    s = text.strip()
    for _ in range(12):
        s = s.strip()
        if s.startswith("∀") or _FORALL_RE.match(s):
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
    """Return the value only if ``tok`` is a *pure* numeric literal.

    Crucially NOT for expressions that merely start with a number: ``2 * g - 2`` is
    not the literal ``2`` (this guards against flagging the Riemann--Hurwitz formula
    ``2*g - 2 = -2*n + degR`` as an unsatisfiable ``2 = -2``).
    """
    m = _NUM_VALUE_RE.fullmatch(tok.strip())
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
    # a concrete list literal's `.length` equated to the wrong numeral
    lm = re.search(r"\[([^\[\]]*)\]\s*(?::[^).]*)?\)?\.length\s*=\s*\(?\s*(-?\d+)", s) \
        or re.search(r"List\.length\s*\[([^\[\]]*)\]\s*=\s*\(?\s*(-?\d+)", s)
    if lm:
        items = lm.group(1).strip()
        n = 0 if not items else items.count(",") + 1
        if n != int(lm.group(2)):
            return True, f"a list literal of length {n} cannot equal {lm.group(2)}"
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
    elif _BARE_IDENT_RE.match(v):
        cand = v
    else:
        return None
    hyp_names = {n for b in decl.binders if b.delimiter == "(" for n in b.names}
    return cand if cand in hyp_names else None


_TAUTOLOGY_ALWAYS = "always"   # true regardless of types
_TAUTOLOGY_NATISH = "natish"   # true only for ℕ-like types (weaker signal)


def _statically_true_shape(s: str) -> tuple[str, str] | None:
    """Recognise conclusions that are provably True without using the hypotheses.

    Returns ``(kind, reason)`` where kind is 'always' (type-independent) or
    'natish' (true only over ℕ-like types — a weaker, type-dependent signal).
    """
    s = s.strip().strip("()").strip()
    if not s:
        return None
    # reflexive iff / order / subset:  A op A
    m = re.match(r"^(.+?)\s*(↔|≤|⊆|≥|⊇)\s*(.+)$", s)
    if m and m.group(1).strip() and m.group(1).strip() == m.group(3).strip():
        return (_TAUTOLOGY_ALWAYS, f"`x {m.group(2)} x` is reflexively true")
    # membership in the universal set
    if re.search(r"∈\s*(Set\.univ|Finset\.univ|⊤)\s*$", s):
        return (_TAUTOLOGY_ALWAYS, "membership in the universal set is trivially true")
    # disjunction containing True, or a reflexive `t = t` disjunct (always true)
    if re.search(r"(^|[^A-Za-z0-9_])True\s*∨", s) or re.search(r"∨\s*True([^A-Za-z0-9_]|$)", s):
        return (_TAUTOLOGY_ALWAYS, "a disjunction containing `True` is trivially true")
    if "∨" in s:
        for part in s.split("∨"):
            em = re.match(r"^\(*\s*(.+?)\s*=\s*(.+?)\s*\)*$", part.strip())
            if em and em.group(1).strip() and em.group(1).strip() == em.group(2).strip():
                return (_TAUTOLOGY_ALWAYS, f"a disjunct `{em.group(1).strip()} = {em.group(1).strip()}` is reflexively true")
    # trivially-inhabited Nonempty/Inhabited
    if re.match(r"^(Nonempty|Inhabited)\s+(Unit|PUnit|True|ℕ|Nat|Bool|Prop)\b", s):
        return (_TAUTOLOGY_ALWAYS, "the type is manifestly inhabited")
    # 0 ≤ e  /  e ≥ 0  (true for every ℕ; type-dependent)
    if re.match(r"^0\s*≤\s*\S", s) or re.match(r"^\S.*≥\s*0$", s) or re.match(r"^0\s*<=\s*\S", s):
        return (_TAUTOLOGY_NATISH, "`0 ≤ _` holds for every natural number")
    return None


def analyze_triviality(
    decls: list[Decl],
    claim_idents: set[str],
    *,
    headline_names: set[str] | None = None,
    def_bodies: dict | None = None,
    notation: dict | None = None,
    min_coverage: float = 0.6,
    min_common: int = 3,
) -> list[Finding]:
    headline_names = headline_names if headline_names is not None else claim_idents
    def_bodies = def_bodies or {}
    notation = notation or {}
    findings: list[Finding] = []
    for d in decls:
        if d.kind not in _THEOREMISH:
            continue
        # "headline" means THIS declaration is an advertised result — not merely that
        # it shares a token with the claim (the earlier bug that escalated harmless
        # helper lemmas). A lone trivial helper elsewhere is a MEDIUM smell, not a
        # repository-condemning CRITICAL.
        headline = bool(d.name) and d.name in headline_names
        loc_sev_crit = Severity.CRITICAL if headline else Severity.MEDIUM
        concl = _conclusion_after_arrows(d.type_text)
        concl_core = concl.strip().strip("()").strip()
        # Resolve the conclusion through `notation` and single-step `def` unfolding,
        # so a trivial statement hidden behind `notation "⟪RH⟫" => True` or a def is
        # still seen (evade-macro-generated).
        concl_norm = normalize_through_notation(concl_core, notation).strip().strip("()").strip()
        _head = concl_norm.split()[0] if concl_norm.split() else ""
        if concl_norm in def_bodies:
            concl_norm = def_bodies[concl_norm].strip().strip("()").strip()
        elif _head in def_bodies:  # conclusion is `SomeDef args` — unfold the head def
            concl_norm = def_bodies[_head].strip().strip("()").strip()

        # 1. trivial conclusion (literal True, or True reached via notation/def)
        if concl_core in _TRIVIAL_PROPS or concl_norm in _TRIVIAL_PROPS:
            via = "" if concl_core in _TRIVIAL_PROPS else " (after unfolding notation/definitions)"
            findings.append(Finding(
                rule="V3-trivial-concl", severity=loc_sev_crit, category="triviality",
                title=f"`{d.kind} {d.name}` concludes `True`{via}",
                detail=f"The goal of `{d.name}` reduces to `True`{via} — logically trivial regardless of the hypotheses.",
                file=d.file, line=d.line, decl=d.name, evidence=d.type_text[:160],
                suggestion="A claim of substance cannot reduce to `True`.",
            ))
        else:
            shape = _statically_true_shape(concl_core) or _statically_true_shape(concl_norm)
            eq = re.match(r"^(.+?)=(.+)$", concl_core)
            if eq and "↔" not in concl_core and find_top_level_token(concl_core, "→") is None \
                    and eq.group(1).strip() and eq.group(1).strip() == eq.group(2).strip():
                findings.append(Finding(
                    rule="V3-refl-concl", severity=loc_sev_crit, category="triviality",
                    title=f"`{d.kind} {d.name}` concludes a reflexive equality",
                    detail=f"The goal `{eq.group(1).strip()} = {eq.group(2).strip()}` has identical sides — provable by `rfl`, says nothing.",
                    file=d.file, line=d.line, decl=d.name, evidence=concl_core[:160],
                ))
            elif shape is not None:
                kind, reason = shape
                # type-independent tautologies are as damning as `True`; ℕ-only ones
                # are a weaker (type-dependent) signal, capped below CRITICAL.
                sev = loc_sev_crit if kind == _TAUTOLOGY_ALWAYS else \
                    (Severity.HIGH if headline else Severity.MEDIUM)
                findings.append(Finding(
                    rule="V3-tautology-concl", severity=sev, category="triviality",
                    title=f"`{d.kind} {d.name}` concludes a statically-true proposition",
                    detail=f"The goal `{concl_core[:80]}` is provably true without using any hypothesis: {reason}.",
                    file=d.file, line=d.line, decl=d.name, evidence=concl_core[:160], confidence=0.7,
                    suggestion="A meaningful theorem's conclusion should not be a tautology that ignores its premises.",
                ))

        # 2. proof is exactly a hypothesis AND that hypothesis is (a paraphrase of)
        #    the conclusion. We require the conclusion's salient tokens to be covered
        #    by the hypothesis type — otherwise `:= h` is a sound definitional
        #    re-export (e.g. `(h : ∃k, n=2*k) : IsEven n := h`), not circularity.
        exact_hyp = _proof_is_exact_hyp(d)
        if exact_hyp is not None:
            hyp_binder = next((b for b in d.binders if exact_hyp in b.names), None)
            concl_toks = salient_tokens(concl)
            hyp_toks = salient_tokens(hyp_binder.type_text) if hyp_binder else set()
            same_statement = bool(concl_toks) and concl_toks <= hyp_toks
            if same_statement:
                findings.append(Finding(
                    rule="V5-exact-hyp", severity=loc_sev_crit, category="assumed-goal",
                    title=f"`{d.kind} {d.name}` is proved by returning hypothesis `{exact_hyp}`",
                    detail=f"The proof is `exact {exact_hyp}` and `{exact_hyp}`'s type matches the conclusion, so the theorem is `({exact_hyp} : C) → C` — it assumes its conclusion.",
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
