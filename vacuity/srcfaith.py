"""Source-faithfulness: do the *formal* hypotheses match the stated *source*?

The subtlest autoformalization failure has no `sorry` and no axiom: the Lean
theorem quietly carries an **extra hypothesis** that the informal/source statement
does not, narrowing (or, in the limit, vacuating) the claim. The user's own
MIPStar/TN audits centre on exactly this ("do not strengthen a paper theorem with a
non-paper hypothesis").

When a declaration ships its informal statement as a `/--  … -/` docstring (as ATLAS
does, and as the textbook lives in `targets.yaml`), we can flag, deterministically,
each explicit propositional hypothesis whose named predicate is **never mentioned in
the source description** — a candidate extra/unstated assumption for human review.

This is a conservative tripwire, not a proof: a terse source may legitimately leave a
hypothesis implicit. The authoritative call is the Layer-2 agent review, which reads
the textbook target and judges whether the hypothesis is genuinely extra.
"""

from __future__ import annotations

import re

from .bridges import _is_plumbing, _is_propositional
from .findings import Finding, Severity
from .leanlex import Decl
from .triviality import _conclusion_after_arrows, salient_tokens

_THEOREMISH = {"theorem", "lemma"}
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")
_CAMEL_RE = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
_PRED_IDENT_RE = re.compile(r"[A-Za-z_][\w.']*")
# predicate heads that are pure plumbing / typeclass and never "extra" mathematically
_PLUMBING_PREDS = {
    "decidableeq", "decidable", "decidablepred", "fintype", "inhabited", "nonempty",
    "ne", "lt", "le", "gt", "ge", "pos", "nat", "int", "fin",
}


def _camel_words(ident: str) -> set[str]:
    """`HasSum` -> {has, sum}; `IsCompact` -> {is, compact}; `Summable` -> {summable}."""
    base = ident.split(".")[-1]
    return {p.lower() for p in _CAMEL_RE.findall(base) if len(p) > 1}


def _doc_word_bag(doc: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(doc) if len(w) > 1}


def _predicate_idents(type_text: str) -> list[str]:
    """Capitalised predicate-like identifiers heading a hypothesis type."""
    return [t for t in _PRED_IDENT_RE.findall(type_text)
            if t.split(".")[-1][:1].isupper()]


def analyze_source_faithfulness(decls: list[Decl]) -> list[Finding]:
    findings: list[Finding] = []
    for d in decls:
        if d.kind not in _THEOREMISH or not d.doc:
            continue
        doc_words = _doc_word_bag(d.doc)
        if len(doc_words) < 4:
            continue  # docstring too thin to judge against
        concl_tokens = salient_tokens(_conclusion_after_arrows(d.type_text))
        for b in d.binders:
            if b.delimiter != "(":
                continue
            bt = b.type_text.strip()
            btoks = salient_tokens(bt)
            if not _is_propositional(bt) or _is_plumbing(bt, btoks):
                continue
            preds = _predicate_idents(bt)
            if not preds:
                continue
            # words the hypothesis is "about" (its named predicates), minus plumbing
            hyp_words: set[str] = set()
            mathy_pred = False
            for p in preds:
                if p.split(".")[-1].lower() in _PLUMBING_PREDS:
                    continue
                w = _camel_words(p)
                if w:
                    mathy_pred = True
                    hyp_words |= w
            if not mathy_pred or not hyp_words:
                continue
            # is ANY of the hypothesis's predicate-words reflected in the source text?
            if hyp_words & doc_words:
                continue
            # Lexical absence alone is too noisy (the source may use a synonym:
            # "Summable" vs "converges"). Only surface it when the hypothesis ALSO
            # shares the conclusion's vocabulary — i.e. it looks like a smuggled crux
            # that the source never states. Even then it is an ADVISORY (LOW, never
            # drives the verdict); the authoritative call is the Layer-2 review that
            # reads the actual textbook target.
            if not (btoks & concl_tokens):
                continue
            findings.append(Finding(
                rule="V6-extra-hyp", severity=Severity.LOW, category="faithfulness",
                title=f"`{d.name}`: hypothesis `{b.name}` may be extra w.r.t. the source",
                detail=(f"The formal statement carries `{b.name} : {bt[:80]}`, whose predicate "
                        f"{sorted(hyp_words)} is not mentioned in the declaration's own source description, "
                        "yet it shares the conclusion's vocabulary. Candidate extra/crux hypothesis to "
                        "verify against the textbook statement (lexical heuristic — confirm semantically)."),
                file=d.file, line=b.line, decl=d.name,
                evidence=f"({b.name} : {bt[:70]})  ||  source: \"{d.doc[:80]}\"", confidence=0.35,
                suggestion="Compare against the textbook source (targets.yaml): if the source has no such premise, the formalization is strictly weaker than the theorem it claims to formalize.",
            ))
    return findings
