"""Identify the *headline* declarations a repo advertises as its result.

We can't know a repo's intended claim a priori, so headline detection is a union
of cheap signals, all overridable by an explicit ``--theorem`` list:

* name matches a big-claim pattern (``p_eq_np``, ``main``/``mainTheorem``,
  ``riemann_hypothesis``, …);
* the statement mentions a complexity-class-shaped identifier (``P``, ``NP`` …);
* the declaration carries a ``@[main]``-ish marker.

It also computes namespace-qualified names so the Lean ``#print axioms`` probe can
resolve them.
"""

from __future__ import annotations

import re

from .leanlex import Decl, mask_noncode, starts_keyword

_THEOREMISH = {"theorem", "lemma", "example"}

_NAME_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in (
        r"^p_?eq(uals)?_?np$", r"^p_?ne_?np$", r"^np_?eq_?p$",
        r"\bp_?vs_?np\b",
        r"^main(_?theorem|_?result|_?thm)?$", r"^final(_?theorem|_?result)?$",
        r"riemann", r"collatz", r"goldbach", r"fermat", r"twin_?prime",
        r"hodge", r"birch", r"navier", r"yang_?mills", r"hilbert",
        r"_?theorem$", r"_?conjecture$",
    )
]
# Complexity-class evidence. Deliberately excludes bare ``P`` (far too common as a
# point/polynomial/predicate variable in genuine maths); ``P`` only counts when it
# co-occurs with ``NP`` (see ``is_headline``).
_COMPLEXITY_RE = re.compile(r"\b(NP|coNP|PSPACE|EXPTIME|EXPSPACE|NEXP|PH|BPP|NL)\b")
_SALIENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.'?]*")
_GENERIC = frozenset({
    "Prop", "Type", "Sort", "True", "False", "Nat", "Int", "Set", "Finset",
    "forall", "fun", "by", "exists",
})


def bare_name(decl: str) -> str | None:
    """Extract a theorem NAME from a label that may be a full signature.

    e.g. ``"theorem p_eq_np : P = NP := rfl"`` -> ``"p_eq_np"``; a bare/dotted name
    passes through. Used by the corpus-eval and live-matrix drivers to sanitise the
    ``headline_decl`` field (agents sometimes return a whole statement there).
    """
    if not decl:
        return None
    m = re.search(r"\b(?:theorem|lemma|def|example)\s+([^\s:({\[]+)", decl)
    if m:
        return m.group(1)
    tok = re.match(r"\s*([A-Za-z_][\w.'!]*)", decl)
    return tok.group(1) if tok else None


def is_headline(decl: Decl) -> bool:
    if decl.kind not in _THEOREMISH or not decl.name:
        return False
    base = decl.name.split(".")[-1]
    if any(p.search(base) for p in _NAME_PATTERNS):
        return True
    if _COMPLEXITY_RE.search(decl.type_text):
        return True
    if any("main" in m.lower() for m in decl.modifiers):
        return True
    return False


def is_complexity_claim(decl: Decl) -> bool:
    """Whether ``decl``'s statement is about complexity classes (enables P/NP heuristics)."""
    return bool(_COMPLEXITY_RE.search(decl.type_text))


def claim_identifiers(headline_decls: list[Decl]) -> set[str]:
    """Salient identifiers that appear in the headline statements (no forced P/NP)."""
    out: set[str] = set()
    for d in headline_decls:
        for tok in _SALIENT_RE.findall(d.type_text):
            if tok in _GENERIC or len(tok) == 1:
                continue
            if tok.startswith("h") and len(tok) > 1 and tok[1].isupper():
                continue
            out.add(tok)
        # Single-letter class names are dropped by salient filtering; re-add the
        # complexity ones only when they genuinely occur in this statement.
        if re.search(r"\bNP\b", d.type_text):
            out.add("NP")
        if re.search(r"\bP\b", d.type_text) and re.search(r"\bNP\b", d.type_text):
            out.add("P")
    return out


def complexity_context(headline_decls: list[Decl]) -> bool:
    return any(is_complexity_claim(d) for d in headline_decls)


def namespace_prefix(masked_text: str, offset: int) -> str:
    """Compute the ``namespace`` prefix in effect at ``offset`` (sections excluded)."""
    stack: list[tuple[str, str | None]] = []  # (kind, name) kind in {ns, sec}
    i = 0
    tok_re = re.compile(r"(?m)^\s*(namespace|section|end)\b[ \t]*([^\s]+)?")
    for m in tok_re.finditer(masked_text):
        if m.start() >= offset:
            break
        kind, name = m.group(1), m.group(2)
        if kind == "namespace":
            stack.append(("ns", name))
        elif kind == "section":
            stack.append(("sec", name))
        elif kind == "end":
            if stack:
                stack.pop()
    return ".".join(n for k, n in stack if k == "ns" and n)


def qualified_name(decl: Decl, file_text: str) -> str:
    """Best-effort fully-qualified name of ``decl`` (its own name may already be dotted)."""
    if "." in decl.name:
        return decl.name  # author wrote a qualified name
    masked = mask_noncode(file_text)
    # find decl offset by line
    offset = sum(len(l) + 1 for l in file_text.splitlines()[: decl.line - 1])
    prefix = namespace_prefix(masked, offset)
    return f"{prefix}.{decl.name}" if prefix else decl.name


def find_headline_decls(
    decls: list[Decl],
    *,
    names: list[str] | None = None,
) -> list[Decl]:
    if names:
        want = set(names) | {n.split(".")[-1] for n in names}
        return [d for d in decls if d.name in want or d.name.split(".")[-1] in want]
    hits = [d for d in decls if is_headline(d)]
    return hits
