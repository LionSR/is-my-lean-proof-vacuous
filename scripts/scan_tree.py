#!/usr/bin/env python3
"""Scan every sub-folder of a Lean monorepo and report one verdict per folder.

For a library that bundles many independent sub-projects (e.g. ATLAS's one folder
per textbook), a single repo-wide verdict is meaningless. This runs the static
detector on each immediate sub-directory that contains Lean files and tabulates the
verdict, severity counts, and a "suspicion score" so the noisiest folders surface.

Usage::

    python3 scripts/scan_tree.py path/to/Atlas --json-out results/atlas_tree.json
    python3 scripts/scan_tree.py path/to/Atlas --depth 1 --top 3
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vacuity.findings import Severity  # noqa: E402
from vacuity.leanlex import read_lean_files  # noqa: E402
from vacuity.scan import scan_repo  # noqa: E402

# rules that indicate genuine vacuity (vs. mere incompleteness/hygiene)
_VAC_PREFIXES = ("V3-", "V4-", "V5-", "V6-")
_VERDICT_ORDER = {"VACUOUS": 0, "UNSOUND-VECTOR": 1, "SUSPECT": 2,
                  "INCOMPLETE": 3, "NO-VACUITY-SIGNAL": 4}
_SEV_W = {Severity.CRITICAL: 100, Severity.HIGH: 25, Severity.MEDIUM: 5, Severity.LOW: 1}


def subfolders_with_lean(root: Path, depth: int) -> list[Path]:
    """Immediate (depth=1) sub-folders that contain at least one Lean file."""
    out = []
    for child in sorted(p for p in root.iterdir() if p.is_dir()):
        if child.name in (".git", ".lake", "build", ".worktrees", "assets"):
            continue
        if read_lean_files(child):
            out.append(child)
    return out


def score(v) -> int:
    s = sum(_SEV_W.get(f.severity, 0) for f in v.findings
            if any(f.rule.startswith(p) for p in _VAC_PREFIXES))
    return s


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root")
    p.add_argument("--depth", type=int, default=1)
    p.add_argument("--top", type=int, default=3, help="top findings to show per folder")
    p.add_argument("--json-out", default=str(ROOT / "results" / "tree_scan.json"))
    args = p.parse_args(argv)

    root = Path(args.root)
    folders = subfolders_with_lean(root, args.depth)
    rows = []
    for d in folders:
        v = scan_repo(d)
        vac_rules = Counter(f.rule for f in v.findings if any(f.rule.startswith(pre) for pre in _VAC_PREFIXES))
        rows.append({
            "folder": d.name,
            "files": v.scanned_files, "decls": v.scanned_decls,
            "verdict": v.label,
            "counts": {s.label: v.count(s) for s in Severity if v.count(s)},
            "score": score(v),
            "top_vacuity_rules": dict(vac_rules.most_common(6)),
            "top_findings": [
                {"rule": f.rule, "sev": f.severity.label, "loc": f"{f.file}:{f.line}", "title": f.title}
                for f in v.by_severity if f.severity >= Severity.MEDIUM
            ][: args.top],
        })

    rows.sort(key=lambda r: (_VERDICT_ORDER.get(r["verdict"], 9), -r["score"]))
    summary = Counter(r["verdict"] for r in rows)
    total_vac_findings = sum(sum(r["top_vacuity_rules"].values()) for r in rows)

    print(f"Scanned {len(rows)} folders under {root}\n")
    print(f"{'folder':<34}{'verdict':<18}{'decls':>6}  {'score':>5}  findings")
    print("-" * 96)
    for r in rows:
        c = ",".join(f"{k}:{v}" for k, v in r["counts"].items()) or "-"
        print(f"{r['folder']:<34}{r['verdict']:<18}{r['decls']:>6}  {r['score']:>5}  {c}")
    print("\nverdict summary:", dict(summary))
    print(f"total vacuity-class (V3/V4/V5/V6) findings across all folders: {total_vac_findings}")

    out = {"root": str(root), "summary": dict(summary), "folders": rows}
    Path(args.json_out).write_text(json.dumps(out, indent=2))
    print(f"\nwrote {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
