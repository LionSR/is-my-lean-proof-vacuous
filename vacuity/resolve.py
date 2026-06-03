"""Bounded definitional unfolding — close indirection-based evasions.

Vacuity that hides behind one layer of indirection (``def NP := ClassUpTo npCode``
with ``def npCode := polyCode``; a conclusion that is a ``def`` name whose body is
the smuggled crux; a trivial statement behind a ``notation``) defeats purely
surface-syntactic checks. These helpers build alias maps and a small normaliser
that unfolds bare-identifier aliases and ``notation`` so two different-looking but
definitionally-equal expressions compare equal.
"""

from __future__ import annotations

import re

from .leanlex import Decl, find_top_level_char

_LAMBDA = re.compile(r"^\s*(fun|λ)\b")
_TOKEN = re.compile(r"[A-Za-z_][\w.'!]*")
_NOTATION_RE = re.compile(r'notation(?::\d+)?\s+"([^"]+)"\s*=>\s*(.+)')


def value_core(value_text: str) -> str:
    """Strip lambda heads and outer parens to the essential RHS expression."""
    s = value_text.strip()
    for _ in range(8):
        s = s.strip()
        if _LAMBDA.match(s):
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


def collect_def_bodies(decls: list[Decl]) -> dict[str, str]:
    """Map ``def``/``abbrev`` names (and their short forms) to their core RHS."""
    bodies: dict[str, str] = {}
    for d in decls:
        if d.kind in ("def", "abbrev") and d.name and d.has_value:
            core = value_core(d.value_text)
            bodies.setdefault(d.name, core)
            bodies.setdefault(d.name.split(".")[-1], core)
    return bodies


def collect_notation(texts) -> dict[str, str]:
    """Map ``notation "TOK" => RHS`` tokens to their expansion (scanned from raw text)."""
    nota: dict[str, str] = {}
    blobs = texts.values() if isinstance(texts, dict) else texts
    for t in blobs:
        for line in t.splitlines():
            ls = line.strip()
            if ls.startswith("--"):
                continue
            m = _NOTATION_RE.search(line)
            if m:
                nota[m.group(1).strip()] = m.group(2).strip()
    return nota


def resolve_core(core: str, bodies: dict[str, str], *, depth: int = 8) -> str:
    """Normalise ``core`` by unfolding bare-identifier aliases up to ``depth`` steps."""
    seen: set[str] = set()
    cur = core.strip()
    for _ in range(depth):
        if cur in seen:
            break
        seen.add(cur)
        # whole-expression alias: `core` is exactly a known def name
        if cur in bodies and bodies[cur].strip() != cur:
            cur = bodies[cur].strip()
            continue
        # token-wise: substitute any alias token whose body is a single identifier
        changed = False

        def sub(m):
            nonlocal changed
            tok = m.group(0)
            body = bodies.get(tok)
            if body and body != tok and _TOKEN.fullmatch(body) and body not in seen:
                changed = True
                return body
            return tok

        nxt = _TOKEN.sub(sub, cur)
        if not changed or nxt == cur:
            break
        cur = nxt
    return cur.strip()


def normalize_through_notation(s: str, nota: dict[str, str]) -> str:
    """Replace notation tokens appearing in ``s`` with their expansions (one pass)."""
    out = s
    for tok, rhs in nota.items():
        if tok in out:
            out = out.replace(tok, rhs)
    return out.strip()
