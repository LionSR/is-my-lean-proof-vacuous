#!/usr/bin/env python3
"""Gather the FACTS about a repo's headline theorem(s) for the agent to judge.

This is a helper, not a detector. It does not decide whether a proof is vacuous —
it lays out the evidence an agent needs to decide: for each headline declaration it
prints the source statement (docstring), the hypotheses, the conclusion, and the
*unfolding chain* of every identifier that resolves to a local definition (so a
hidden ``def NP := P`` or ``def Conjecture := True`` is visible), plus the token
hazards present in the file. Triviality / bridge / faithfulness judgements are left
to the reader of this brief.

    python3 scripts/lean_facts.py <REPO> [--theorem NAME] [--include SUB] [--exclude SUB]
                                         [--json-out facts.json]

Pure source analysis — no build, no LLM. Pairs with ``lean_axiom_probe.py`` (the
kernel ``#print axioms`` audit) and the ``lean-vacuity-check`` skill.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vacuity.headline import find_headline_decls, qualified_name  # noqa: E402
from vacuity.leanlex import (  # noqa: E402
    conclusion_after_arrows, find_top_level_token, parse_decls, read_lean_files,
)
from vacuity.resolve import collect_def_bodies, value_core  # noqa: E402
from vacuity.scan import _matches as _path_matches  # reuse the include/exclude matcher  # noqa: E402
from vacuity.tokens import scan_tokens  # noqa: E402

_TOKEN = re.compile(r"[A-Za-z_][\w.']*")


def _arrow_hyps(type_text: str) -> list[str]:
    """The leading top-level ``→``/``->`` hypotheses of a type (conclusion dropped)."""
    s = type_text.strip()
    hyps: list[str] = []
    for _ in range(20):
        s = s.strip()
        a = find_top_level_token(s, "→")
        tok = "→"
        if a is None:
            a = find_top_level_token(s, "->")
            tok = "->"
        if a is None:
            break
        hyps.append(s[:a].strip())
        s = s[a + len(tok):]
    return [h for h in hyps if h]


def _unfold_chain(statement: str, bodies: dict[str, str], *, depth: int = 8) -> dict[str, str]:
    """Every local definition reachable from ``statement`` -> its core body.

    BFS over identifier references so the agent sees the whole indirection chain
    (``NP := ClassUpTo npCode``; ``npCode := polyCode``; …), not just the first hop.
    """
    out: dict[str, str] = {}
    frontier = set(_TOKEN.findall(statement))
    for _ in range(depth):
        nxt: set[str] = set()
        for tok in frontier:
            name = tok if tok in bodies else tok.split(".")[-1]
            if name in bodies and name not in out:
                body = bodies[name].strip()
                if body and body != name:
                    out[name] = body
                    nxt |= set(_TOKEN.findall(body))
        frontier = nxt - set(out)
        if not frontier:
            break
    return out


def facts_for(root: Path, *, theorem_names=None, include=None, exclude=None) -> dict:
    root = Path(root)
    files = read_lean_files(root) if root.is_dir() else [root]
    if (include or exclude) and root.is_dir():
        files = [f for f in files
                 if (not include or _path_matches(str(f.relative_to(root)), include))
                 and not (exclude and _path_matches(str(f.relative_to(root)), exclude))]
    all_decls, file_texts = [], {}
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = str(f.relative_to(root)) if root.is_dir() else f.name
        file_texts[rel] = text
        all_decls.extend(parse_decls(text, file=rel))

    bodies = collect_def_bodies(all_decls)
    headline = find_headline_decls(all_decls, names=theorem_names)
    items = []
    for d in headline:
        binders = [{"names": list(b.names), "delimiter": b.delimiter, "type": b.type_text.strip()}
                   for b in d.binders]
        concl = conclusion_after_arrows(d.type_text).strip()
        statement = d.type_text + " " + " ".join(b.type_text for b in d.binders)
        haz = [{"rule": x.rule, "line": x.line} for x in scan_tokens(file_texts.get(d.file, ""), file=d.file)]
        items.append({
            "name": qualified_name(d, file_texts.get(d.file, "")) if d.file else d.name,
            "file": d.file, "line": d.line, "kind": d.kind,
            "source_docstring": (d.doc or "").strip(),
            "statement": d.type_text.strip(),
            "binder_hypotheses": binders,
            "arrow_hypotheses": _arrow_hyps(d.type_text),
            "conclusion": concl,
            "proof_term": re.sub(r"\s+", " ", value_core(d.value_text)).strip() if d.has_value else "",
            "unfolds": _unfold_chain(statement, bodies),
            "token_hazards_in_file": haz,
        })
    return {"root": str(root), "scanned_files": len(files), "scanned_decls": len(all_decls),
            "headline": items}


def _md(facts: dict) -> str:
    out = [f"# Vacuity facts — {facts['root']}",
           "",
           "_Evidence only. Run `scripts/lean_axiom_probe.py` for the kernel axiom closure, "
           "then judge triviality / assumed-goal / faithfulness yourself._",
           f"\nScanned {facts['scanned_files']} files, {facts['scanned_decls']} declarations.\n"]
    if not facts["headline"]:
        out.append("No headline theorem auto-detected — pass `--theorem NAME`.")
    for h in facts["headline"]:
        out += [f"## `{h['name']}`  ({h['file']}:{h['line']})", ""]
        out.append(f"- **Source (docstring):** {h['source_docstring'] or '— none —'}")
        out.append(f"- **Statement:** `{h['statement']}`")
        if h["binder_hypotheses"]:
            close = {"(": ")", "{": "}", "[": "]", "⦃": "⦄"}
            out.append("- **Binder hypotheses:**")
            out += [f"    - `{b['delimiter']}{' '.join(b['names'])} : {b['type']}{close.get(b['delimiter'], '')}`"
                    for b in h["binder_hypotheses"]]
        if h["arrow_hypotheses"]:
            out.append("- **Arrow hypotheses:** " + ", ".join(f"`{a}`" for a in h["arrow_hypotheses"]))
        out.append(f"- **Conclusion:** `{h['conclusion']}`")
        if h["proof_term"]:
            out.append(f"- **Proof term:** `{h['proof_term'][:200]}`")
        if h["unfolds"]:
            out.append("- **Unfolds (chase these to primitives):**")
            out += [f"    - `{k} := {v[:160]}`" for k, v in h["unfolds"].items()]
        if h["token_hazards_in_file"]:
            haz = ", ".join(f"{x['rule']}@{x['line']}" for x in h["token_hazards_in_file"][:12])
            out.append(f"- **Token hazards in file:** {haz}")
        out.append("")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo")
    p.add_argument("--theorem", action="append", default=None)
    p.add_argument("--include", action="append", default=None)
    p.add_argument("--exclude", action="append", default=None)
    p.add_argument("--json-out", help="also write the structured facts to this JSON file")
    args = p.parse_args(argv)

    facts = facts_for(Path(args.repo), theorem_names=args.theorem,
                      include=args.include, exclude=args.exclude)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(facts, indent=2))
    print(_md(facts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
