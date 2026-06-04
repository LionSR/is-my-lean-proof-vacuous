#!/usr/bin/env python3
"""Assemble the per-audit vacuity BRIEF.md — one ordered reading surface for the agent.

The brief is organised by the DECISION the agent makes, per headline theorem, not by
which script produced what. Reading it top-to-bottom is the reasoning path:

    1 Soundness      — kernel #print axioms closure + token-hazard facts
    2 The statement  — hypotheses, conclusion, the unfold chain to primitives
    3 Paper vs Lean  — the paper statement beside the Lean one (weakening diff)
    4 Decision       — a checklist the agent fills in, writing faithfulness.json

It only gathers FACTS (via lean_facts + tex_lean_compare + a kernel-audit JSON); the
triviality / assumed-goal / faithfulness judgements are the agent's. Writes a per-audit
directory with the JSON records beside BRIEF.md.

    python3 scripts/make_brief.py REPO [--theorem N] [--include S] [--exclude S]
            [--lean-subdir SUB] [--axioms results/axioms.json] [--out-dir DIR]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lean_facts import facts_for  # noqa: E402
from tex_lean_compare import compare  # noqa: E402
from vacuity.scan import scan_repo  # noqa: E402


def _soundness_md(name: str, axioms: dict | None, hazards: list[dict]) -> list[str]:
    out = ["### 1 · Soundness — kernel + keyword facts (the hard signals)"]
    tgt = axioms.get("targets", {}).get(name) if axioms else None
    if axioms and axioms.get("ran") and tgt is not None:
        closure = ", ".join(tgt.get("axioms", [])) or "none"
        marks = []
        if tgt.get("sorry"):
            marks.append("**sorryAx — NOT proved**")
        if tgt.get("custom"):
            marks.append("**custom axiom(s): " + ", ".join(tgt["custom"]) + " — content assumed**")
        if tgt.get("compiler_trust"):
            marks.append("compiler-trust (native_decide)")
        out.append(f"- `#print axioms` closure: {closure}")
        out.append(f"- kernel reads: {'; '.join(marks) if marks else 'clean (only standard axioms)'}")
    elif axioms and not axioms.get("ran"):
        out.append("- kernel audit did **not** run: " + str(axioms.get("error", ""))[:160])
    else:
        out.append("- kernel `#print axioms` audit not supplied — run `scripts/lean_axiom_probe.py` "
                   "(`--axioms` here). This is the one decisive soundness fact.")
    if hazards:
        out.append("- token hazards in file: " + ", ".join(f"`{h['rule']}`@{h['line']}" for h in hazards[:12]))
    return out


def _statement_md(h: dict) -> list[str]:
    close = {"(": ")", "{": "}", "[": "]", "⦃": "⦄"}
    out = ["### 2 · The statement, unfolded (facts)"]
    out.append(f"- source docstring: {h['source_docstring'] or '— none —'}")
    out.append(f"- statement: `{h['statement']}`")
    if h["binder_hypotheses"]:
        out.append("- binder hypotheses:")
        out += [f"    - `{b['delimiter']}{' '.join(b['names'])} : {b['type']}{close.get(b['delimiter'], '')}`"
                for b in h["binder_hypotheses"]]
    if h["arrow_hypotheses"]:
        out.append("- arrow hypotheses: " + ", ".join(f"`{a}`" for a in h["arrow_hypotheses"]))
    out.append(f"- conclusion: `{h['conclusion']}`")
    if h["unfolds"]:
        out.append("- unfold chain (chase to primitives):")
        out += [f"    - `{k} := {v[:160]}`" for k, v in h["unfolds"].items()]
    return out


def _paper_md(pair: dict | None) -> list[str]:
    out = ["### 3 · Paper vs Lean — faithfulness / weakening "
           "(assume weakened until shown otherwise)"]
    if not pair or not pair.get("latex"):
        out.append("- no matching LaTeX statement found; use the docstring / `targets.yaml` as the "
                   "source. If the repo ships a paper PDF, **read it directly** and compare.")
        return out
    tx, lt = pair["latex"], pair["lean"]
    out.append(f"- paper [{tx['env']}] {tx.get('name') or tx.get('label') or ''}: "
               + tx["statement"][:400].replace("\n", " "))
    out.append(f"- lean hypotheses: {lt['hypotheses'] or '(none)'}")
    out.append(f"- lean statement: `{lt['statement']}`")
    out.append("- diff: does the Lean **add a hypothesis** the paper lacks, or **narrow the "
               "conclusion** (special case, `→` for the paper's `↔`, swapped `∀`/`∃`)?")
    return out


_DECIDE = """### 4 · Decision  (record in faithfulness.json)
- [ ] **sound?** kernel closure has no `sorryAx` and no custom axiom
- [ ] **non-trivial?** the conclusion is not `True` / `x = x` once the unfold chain is followed
- [ ] **faithful?** no hypothesis added beyond the paper, and the conclusion is not weakened
→ verdict (`VACUOUS` / `UNSOUND-VECTOR` / `SUSPECT` / `INCOMPLETE` / `NO-VACUITY-SIGNAL`) + the single fact that decides it
"""


def build(repo: Path, *, theorem=None, include=None, exclude=None,
          lean_subdir="", axioms_path=None) -> tuple[str, dict, dict]:
    facts = facts_for(repo, theorem_names=theorem, include=include, exclude=exclude)
    cmp = compare(repo, lean_subdir=lean_subdir)
    axioms = json.loads(Path(axioms_path).read_text()) if axioms_path else None
    verdict = scan_repo(repo, theorem_names=theorem, axiom_audit=axioms,
                        include=include, exclude=exclude)
    obs: dict[str, list[str]] = {}
    for fnd in verdict.findings:
        if fnd.category == "observation":
            obs.setdefault((fnd.decl or "").split(".")[-1], []).append(f"{fnd.rule}: {fnd.title}")
    by_lean = {p["lean"]["name"]: p for p in cmp["pairs"]}

    md = [f"# Vacuity brief — {repo}",
          "",
          "_These are FACTS. Decide soundness, triviality, and faithfulness yourself; "
          "do not trust a green build. Read the repo's README/paper for the advertised claim._",
          f"\nScanned {facts['scanned_files']} files, {facts['scanned_decls']} declarations. "
          f"LaTeX sources: {cmp['sources'] or '(none — use docstrings/targets.yaml or the PDF)'}.",
          f"\n**Deterministic floor (kernel + keyword facts only):** {verdict.label}. "
          "The structural observations below are advisory; your verdict from the facts may be stricter.",
          ""]
    if not facts["headline"]:
        md.append("No headline theorem auto-detected — pass `--theorem NAME`.")
    for h in facts["headline"]:
        short = h["name"].split(".")[-1]
        pair = by_lean.get(h["name"]) or by_lean.get(short)
        md += [f"## `{h['name']}`  ({h['file']}:{h['line']})", ""]
        md += _soundness_md(h["name"], axioms, h["token_hazards_in_file"]) + [""]
        md += _statement_md(h)
        for line in obs.get(short, []):
            md.append(f"- structural observation (advisory): {line}")
        md += [""]
        md += _paper_md(pair) + [""]
        md.append(_DECIDE)
    return "\n".join(md) + "\n", facts, cmp


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo")
    p.add_argument("--theorem", action="append", default=None)
    p.add_argument("--include", action="append", default=None)
    p.add_argument("--exclude", action="append", default=None)
    p.add_argument("--lean-subdir", default="")
    p.add_argument("--axioms", help="kernel #print axioms JSON from lean_axiom_probe.py")
    p.add_argument("--out-dir", help="per-audit directory (default: audits/<repo>)")
    args = p.parse_args(argv)

    repo = Path(args.repo)
    brief, facts, cmp = build(repo, theorem=args.theorem, include=args.include,
                              exclude=args.exclude, lean_subdir=args.lean_subdir,
                              axioms_path=args.axioms)
    out_dir = Path(args.out_dir) if args.out_dir else ROOT / "audits" / repo.resolve().name
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "facts.json").write_text(json.dumps(facts, indent=2))
    (out_dir / "source-vs-lean.json").write_text(json.dumps(cmp, indent=2))
    (out_dir / "BRIEF.md").write_text(brief)
    print(brief)
    print(f"[ok] wrote {out_dir}/BRIEF.md (+ facts.json, source-vs-lean.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
