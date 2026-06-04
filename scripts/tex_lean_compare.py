#!/usr/bin/env python3
"""Lay a repo's LaTeX theorem statements next to its Lean theorems for a faithfulness diff.

If a Lean repo ships a paper/blueprint (``.tex``), the LaTeX is the authority on what
each theorem claims. This pairs the two so a reviewer (human or the Layer-2 agent) can
check, per theorem: does the Lean ADD hypotheses the LaTeX doesn't have (strictly
weaker), DROP a conclusion, or restate the goal as a trivial definition?

It does the cheap alignment (by label/name token overlap) and prints both sides; the
semantic verdict is the agent's. Emits JSON for downstream use.

Usage::

    python3 scripts/tex_lean_compare.py REPO [--lean-subdir SUB] [--json-out f.json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vacuity.headline import find_headline_decls  # noqa: E402
from vacuity.leanlex import parse_decls, read_lean_files  # noqa: E402
from vacuity.texsource import tex_summary  # noqa: E402

_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]{2,}")


def _words(s: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(s)}


def compare(repo: Path, *, lean_subdir: str = "") -> dict:
    """Pair each Lean headline theorem with its best-matching LaTeX statement.

    Returns ``{"sources": [...], "pairs": [{"lean", "latex", "overlap"}]}``. The
    alignment is cheap (word overlap); the semantic weakening verdict is the agent's.
    """
    repo = Path(repo)
    tex = tex_summary(repo)
    lean_root = repo / lean_subdir if lean_subdir else repo
    decls = []
    for f in read_lean_files(lean_root):
        decls += parse_decls(f.read_text(errors="replace"),
                             file=str(f.relative_to(repo)) if repo in f.parents or repo == f.parent else f.name)
    lean_thms = [{"name": d.name, "file": d.file, "line": d.line,
                  "statement": re.sub(r"\s+", " ", d.type_text)[:300],
                  "hypotheses": [b.name + " : " + re.sub(r"\s+", " ", b.type_text)[:120]
                                 for b in d.binders if b.delimiter == "("]}
                 for d in find_headline_decls(decls)]
    pairs = []
    for lt in lean_thms:
        lw = _words(lt["name"]) | _words(lt["statement"])
        best, score = None, 0
        for tx in tex["statements"]:
            sc = len(lw & (_words(tx["name"]) | _words(tx["label"]) | _words(tx["statement"])))
            if sc > score:
                best, score = tx, sc
        pairs.append({"lean": lt, "latex": best, "overlap": score})
    return {"sources": tex["sources"], "pairs": pairs}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo")
    p.add_argument("--lean-subdir", default="", help="restrict Lean scan to this subpath")
    p.add_argument("--json-out")
    args = p.parse_args(argv)

    out = compare(Path(args.repo), lean_subdir=args.lean_subdir)
    pairs = out["pairs"]

    print(f"LaTeX sources: {out['sources'] or '(none)'}")
    print(f"Lean headline theorems: {len(pairs)}\n")
    for pr in pairs:
        lt, tx = pr["lean"], pr["latex"]
        print("=" * 90)
        print(f"LEAN  {lt['name']}  ({lt['file']}:{lt['line']})")
        print(f"  statement : {lt['statement']}")
        print(f"  hypotheses: {lt['hypotheses'] or '(none)'}")
        if tx:
            print(f"LATEX [{tx['env']}] {tx['name'] or tx['label']}  ({Path(tx['file']).name})  overlap={pr['overlap']}")
            print(f"  statement : {tx['statement'][:280]}")
        else:
            print("LATEX (no matching environment found)")
        print("  → REVIEW: does the Lean add hypotheses absent from the LaTeX, or weaken the conclusion?")
    if not out["sources"]:
        print("No LaTeX source in this repo — fall back to docstrings / targets.yaml as the source.")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(out, indent=2))
        print(f"\nwrote {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
