"""Bridge / extra-hypothesis detection — the subtle, most common vacuity.

The hardest fakes compile cleanly, use no ``sorry`` or ``axiom``, and state a
*real-looking* theorem. They cheat by **moving the crux into a hypothesis**: the
hard mathematical content is taken as an extra assumption (a "bridge", "connection
hypothesis", "residual", "repair input", "assumptions bundle", an oracle), so the
proof body only has to plug it in. The theorem ``(crux : Hard) → Hard`` is true and
useless. The user's own MIPStar/TN audits track exactly this anti-pattern (issue
#493 "conclusion-shaped hypotheses", and the "do not replace a `sorry` with an
extra connection hypothesis" rule).

Heuristics, all conservative tripwires for human review:

* **assumed thesis** — a hypothesis whose salient tokens cover the conclusion's
  (the A1 / conclusion-shaped case, generalised beyond existentials).
* **assumed hard direction** — a hypothesis ``A → B`` whose codomain ``B`` covers
  the conclusion; the difficult implication is assumed and the proof just applies it.
* **bridge-named hypothesis** — a substantive propositional hypothesis whose binder
  name advertises that it is the crux (``bridge``/``key``/``oracle``/``assumption``…).
* **content-in-hypotheses** — a (near-)trivial conclusion guarded by one or more
  substantive propositional hypotheses: the statement says little on its own.
"""

from __future__ import annotations

import re

from .findings import Finding, Severity
from .leanlex import Decl, find_top_level_token
from .triviality import _conclusion_after_arrows, salient_tokens

_THEOREMISH = {"theorem", "lemma", "example"}

# Binder names that advertise a smuggled crux.
_BRIDGE_NAME_RE = re.compile(
    r"(?i)^h?_?(bridge|conn|connect|connection|link|glue|key|crux|main|hard|"
    r"oracle|assume|assumption|assumption|assumptions|hyp|hyps|reduction|reduce|"
    r"residual|repair|witness|sufficien\w*|provide[sd]?|given|magic|blackbox|"
    r"cheat|admit|grant|posit|stipulat\w*)$"
)
_TRIVIAL_CONCL = {"True", "⊤"}


def _is_propositional(t: str) -> bool:
    t = t.strip()
    return any(s in t for s in ("=", "≠", "<", "≤", ">", "≥", "→", "->", "↔", "∃", "∀", "∈", "∉", "∧", "∨")) \
        or t in ("True", "False", "⊤", "⊥") \
        or bool(re.match(r"^[A-Z]", t))


def _is_plumbing(bt: str, btoks: set[str]) -> bool:
    """Order/numeric/size side-conditions that are not the mathematical content."""
    s = bt.strip()
    if len(btoks) == 0:
        return True  # e.g. `5 ≤ n`, `0 < k`, `n ≠ 0` — only single-char / numeric tokens
    # `0 < n`, `n ≤ m`, `n ≠ 0` style with at most one salient token
    if len(btoks) <= 1 and re.search(r"[<≤>≥≠]", s) and "→" not in s and "↔" not in s \
            and "∃" not in s and "∀" not in s:
        return True
    return False


def _codomain(arrow_type: str) -> str:
    """Return the final codomain after the last top-level arrow, else ''."""
    s = arrow_type.strip()
    last = None
    pos = 0
    while True:
        nxt = find_top_level_token(s, "→", pos)
        if nxt is None:
            break
        last = nxt + len("→")
        pos = nxt + len("→")
    if last is None:
        # try ascii ->
        pos = 0
        while True:
            nxt = find_top_level_token(s, "->", pos)
            if nxt is None:
                break
            last = nxt + 2
            pos = nxt + 2
    return s[last:].strip() if last is not None else ""


def _coverage(small: set[str], target: set[str]) -> float:
    return len(small & target) / len(target) if target else 0.0


def analyze_bridges(
    decls: list[Decl],
    claim_idents: set[str],
    *,
    complexity_context: bool = False,
    min_coverage: float = 0.55,
    min_common: int = 3,
) -> list[Finding]:
    findings: list[Finding] = []
    for d in decls:
        if d.kind not in _THEOREMISH:
            continue
        concl = _conclusion_after_arrows(d.type_text)
        concl_core = concl.strip().strip("()").strip()
        concl_tokens = salient_tokens(concl)
        headline = bool(claim_idents & salient_tokens(d.type_text))
        sev_hi = Severity.HIGH if headline else Severity.MEDIUM
        sev_md = Severity.MEDIUM if headline else Severity.LOW
        concl_trivial = concl_core in _TRIVIAL_CONCL or (
            bool(re.match(r"^(.+?)=(.+)$", concl_core))
            and (lambda m: m and m.group(1).strip() == m.group(2).strip())(re.match(r"^(.+?)=(.+)$", concl_core))
        )

        subst_props: list[tuple[str, str, int, set[str]]] = []  # (name, type, line, tokens)
        for b in d.binders:
            if b.delimiter != "(":
                continue
            bt = b.type_text.strip()
            if not _is_propositional(bt):
                continue
            btoks = salient_tokens(bt)
            if _is_plumbing(bt, btoks):
                continue
            subst_props.append((b.name, bt, b.line, btoks))

            # (a) bridge-named hypothesis
            if any(_BRIDGE_NAME_RE.match(n) for n in b.names):
                findings.append(Finding(
                    rule="V5-bridge-named", severity=sev_hi, category="assumed-goal",
                    title=f"`{d.kind} {d.name}` takes a crux-named hypothesis `{b.name}`",
                    detail=(f"Hypothesis `{b.name} : {bt[:90]}` is a substantive proposition whose name "
                            "advertises it as the crux/bridge. Proving a result *given* its hard step is not proving it."),
                    file=d.file, line=b.line, decl=d.name, evidence=f"({b.name} : {bt[:90]})", confidence=0.55,
                    suggestion="Check this assumption is a cited known result, not the very thing the theorem should establish.",
                ))

            # (b) assumed hard direction: hypothesis A → B with B covering the conclusion
            cod = _codomain(bt)
            if cod:
                cod_tokens = salient_tokens(cod)
                if concl_tokens and len(cod_tokens & concl_tokens) >= min_common \
                        and _coverage(cod_tokens, concl_tokens) >= min_coverage:
                    findings.append(Finding(
                        rule="V5-assumed-direction", severity=sev_hi, category="assumed-goal",
                        title=f"`{d.kind} {d.name}` assumes the hard implication as hypothesis `{b.name}`",
                        detail=(f"Hypothesis `{b.name}` is `… → {cod[:70]}`, whose codomain covers the conclusion; "
                                "the proof can finish by applying it. The difficult direction is assumed, not proved."),
                        file=d.file, line=b.line, decl=d.name, evidence=f"({b.name} : {bt[:90]})", confidence=0.55,
                        suggestion="Verify the antecedent of this hypothesis is genuinely easier than the conclusion, and that the hypothesis itself is justified.",
                    ))
                    continue  # already the strongest signal for this binder

            # (c) assumed thesis: hypothesis tokens cover the conclusion's
            if concl_tokens and len(btoks & concl_tokens) >= min_common \
                    and _coverage(btoks, concl_tokens) >= min_coverage:
                findings.append(Finding(
                    rule="V5-assumed-thesis", severity=sev_hi, category="assumed-goal",
                    title=f"`{d.kind} {d.name}` has a conclusion-shaped hypothesis `{b.name}`",
                    detail=(f"Hypothesis `{b.name}` shares {len(btoks & concl_tokens)}/{len(concl_tokens)} salient "
                            f"tokens with the conclusion ({_coverage(btoks, concl_tokens):.0%}); the theorem may assume "
                            "(a paraphrase of) its own thesis."),
                    file=d.file, line=b.line, decl=d.name, evidence=f"({b.name} : {bt[:90]})", confidence=0.55,
                    suggestion="If the hypothesis is the same statement as the goal, the proof is circular.",
                ))

        # (d) content-in-hypotheses: trivial conclusion guarded by substantive props
        if concl_trivial and subst_props:
            names = ", ".join(n for n, *_ in subst_props[:4])
            findings.append(Finding(
                rule="V5-content-in-hyps",
                severity=Severity.CRITICAL if (headline and concl_core in _TRIVIAL_CONCL) else sev_hi,
                category="assumed-goal",
                title=f"`{d.kind} {d.name}` has a trivial conclusion but {len(subst_props)} substantive hypothesis(es)",
                detail=(f"The conclusion is `{concl_core[:50]}` (trivial), while the real content sits in assumed "
                        f"hypotheses ({names}). The statement asserts almost nothing on its own."),
                file=d.file, line=d.line, decl=d.name, evidence=d.type_text[:140], confidence=0.6,
                suggestion="A meaningful theorem's content should be in its conclusion, not parked in its premises.",
            ))
    return findings
