#!/usr/bin/env python3
"""Produce a professional LaTeX vacuity report for a Lean repo.

Single source of truth: it runs the deterministic scan (`vacuity.scan_repo`),
optionally folds in a precomputed kernel axiom audit (`--axioms`, from
`scripts/lean_axiom_probe.py`) and your Layer-2 faithfulness findings
(`--faithfulness`), and renders one ``.tex`` (compiling a PDF with `--pdf`).

Faithfulness JSON schema — a list of objects::

    [{"decl": "p_equals_np", "term": "P_equals_NP", "claim": "the class NP",
      "finding": "P_equals_NP is defined as `True`, not an equality of classes",
      "severity": "CRITICAL", "evidence": "def P_equals_NP : Prop := True"}]

Usage::

    python3 scripts/vacuity_report.py REPO --theorem p_equals_np \
        --axioms results/axioms.json --faithfulness results/faith.json \
        --out report/repo.tex --pdf
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vacuity.report_tex import render_repo_report  # noqa: E402
from vacuity.scan import scan_repo  # noqa: E402


def _compile_pdf(tex_path: Path) -> bool:
    tool = shutil.which("latexmk") or shutil.which("pdflatex")
    if not tool:
        print("[warn] no latexmk/pdflatex on PATH; wrote .tex only", file=sys.stderr)
        return False
    cwd = tex_path.parent
    if tool.endswith("latexmk"):
        cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", tex_path.name]
    else:
        cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name]
    ok = True
    for _ in range(1 if tool.endswith("latexmk") else 2):
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        ok = r.returncode == 0
        if not ok:
            print("\n".join((r.stdout or "").splitlines()[-25:]), file=sys.stderr)
            break
    return ok


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo")
    p.add_argument("--theorem", action="append", default=None)
    p.add_argument("--include", action="append", default=None)
    p.add_argument("--exclude", action="append", default=None)
    p.add_argument("--axioms", help="precomputed axiom-audit JSON from lean_axiom_probe.py")
    p.add_argument("--faithfulness", help="Layer-2 faithfulness findings JSON")
    p.add_argument("--name", help="human-readable report title (default: the repo's folder name)")
    p.add_argument("--out", help="output .tex path "
                   "(default: report/vacuity-<repo>-<YYYY-MM-DD>.tex)")
    p.add_argument("--pdf", action="store_true", help="also compile a PDF")
    args = p.parse_args(argv)

    audit = json.loads(Path(args.axioms).read_text()) if args.axioms else None
    faith = json.loads(Path(args.faithfulness).read_text()) if args.faithfulness else None

    verdict = scan_repo(Path(args.repo), theorem_names=args.theorem,
                        axiom_audit=audit, include=args.include, exclude=args.exclude)
    # Readable defaults: title from the repo's folder name, file name dated so a
    # directory of reports stays legible (never a generic "report.tex").
    repo_name = Path(args.repo).resolve().name
    repo_slug = re.sub(r"[^A-Za-z0-9._-]+", "-", repo_name).strip("-") or "repo"
    name = args.name or repo_name
    today = datetime.date.today().isoformat()
    tex = render_repo_report(name, verdict.to_dict(), axiom_audit=audit,
                             faithfulness=faith, generated_on=today)

    out = Path(args.out) if args.out else Path(f"report/vacuity-{repo_slug}-{today}.tex")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tex)
    print(f"[ok] wrote {out}  (verdict: {verdict.label})")
    if args.pdf and _compile_pdf(out):
        print(f"[ok] compiled {out.with_suffix('.pdf')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
