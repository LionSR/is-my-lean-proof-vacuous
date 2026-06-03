"""Detect LaTeX sources in a repo and extract their theorem statements.

When a Lean repo ships a paper or blueprint (``.tex``), that LaTeX is the *source
of truth* for what each theorem claims — including its hypotheses. Comparing the
LaTeX statement against the Lean statement is the strongest faithfulness check:
the Lean must not add hypotheses the paper doesn't have, nor weaken the conclusion.

This module finds the ``.tex`` files and pulls out theorem-like environments
(standard ones plus any declared via ``\\newtheorem``). The actual statement-vs-
statement judgement is the Layer-2 agent's job; this just lays the two side by side.
"""

from __future__ import annotations

import re
from pathlib import Path

_STD_THM_ENVS = ("theorem", "lemma", "proposition", "corollary", "definition",
                 "conjecture", "claim", "fact", "thm", "lem", "prop", "cor", "defn")
_NEWTHM_RE = re.compile(r"\\newtheorem\*?\{([^}]+)\}")
_LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
_SKIP_DIRS = (".lake", ".git", "build", ".worktrees", "_minted")


def find_tex_sources(root: Path) -> list[Path]:
    root = Path(root)
    if root.is_file():
        return [root] if root.suffix == ".tex" else []
    out: list[Path] = []
    for p in sorted(root.rglob("*.tex")):
        if any(s in p.parts for s in _SKIP_DIRS):
            continue
        out.append(p)
    return out


def theorem_environments(text: str) -> list[str]:
    """Standard theorem-like envs plus any declared via ``\\newtheorem``."""
    return sorted(set(_STD_THM_ENVS) | set(_NEWTHM_RE.findall(text)))


def extract_tex_statements(text: str) -> list[dict]:
    """Pull ``\\begin{env}[name] … \\end{env}`` theorem statements from LaTeX."""
    out: list[dict] = []
    for env in theorem_environments(text):
        pat = re.compile(r"\\begin\{" + re.escape(env) + r"\}(\[[^\]]*\])?(.*?)\\end\{"
                         + re.escape(env) + r"\}", re.DOTALL)
        for m in pat.finditer(text):
            name = (m.group(1) or "").strip("[]")
            body = re.sub(r"\s+", " ", m.group(2)).strip()
            lab = _LABEL_RE.search(body)
            out.append({"env": env, "name": name,
                        "label": lab.group(1) if lab else "",
                        "statement": body[:700]})
    return out


def tex_summary(root: Path) -> dict:
    """All LaTeX sources under ``root`` and their extracted theorem statements."""
    sources, statements = [], []
    for p in find_tex_sources(root):
        try:
            text = p.read_text(errors="replace")
        except OSError:
            continue
        sources.append(str(p))
        for s in extract_tex_statements(text):
            s["file"] = str(p)
            statements.append(s)
    return {"sources": sources, "statements": statements}
