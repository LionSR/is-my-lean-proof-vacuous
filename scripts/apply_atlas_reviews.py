#!/usr/bin/env python3
"""Fold the agentic ATLAS reviews into per-folder faithfulness JSON + regenerate reports.

Input: the atlas-reviews workflow output JSON ({... "result": {"reviews": [...]}} or
{"reviews": [...]}). For each review it writes
``results/atlas_reviews/<folder>.json`` = {review, findings} and regenerates
``report/atlas/<folder>.{tex,pdf}`` with ``--faithfulness`` so the report carries the
expert "why" prose plus the per-statement faithfulness items.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS = ROOT / "examples" / "external" / "atlas-lean" / "Atlas"
OUTDIR = ROOT / "results" / "atlas_reviews"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="workflow output JSON")
    p.add_argument("--no-pdf", action="store_true")
    args = p.parse_args(argv)

    raw = json.loads(Path(args.input).read_text())
    if isinstance(raw, dict) and "result" in raw and isinstance(raw["result"], dict):
        raw = raw["result"]
    reviews = raw.get("reviews", raw if isinstance(raw, list) else [])
    OUTDIR.mkdir(parents=True, exist_ok=True)

    done = 0
    for r in reviews:
        folder = r.get("folder") or r.get("_folder")
        if not folder or not (ATLAS / folder).is_dir():
            print(f"[skip] {folder}")
            continue
        payload = {"review": r.get("review", ""), "findings": r.get("faithfulness", [])}
        fj = OUTDIR / f"{folder}.json"
        fj.write_text(json.dumps(payload, indent=2))
        cmd = [sys.executable, str(ROOT / "scripts" / "vacuity_report.py"), str(ATLAS / folder),
               "--name", f"ATLAS / {folder}", "--faithfulness", str(fj),
               "--out", str(ROOT / "report" / "atlas" / f"{folder}.tex")]
        if not args.no_pdf:
            cmd.append("--pdf")
        res = subprocess.run(cmd, capture_output=True, text=True)
        ok = res.returncode == 0
        done += ok
        print(f"[{'ok' if ok else 'FAIL'}] {folder}  agrees={r.get('verdict_agrees')}")
        if not ok:
            print("   ", (res.stderr or res.stdout)[-200:])
    print(f"\nregenerated {done}/{len(reviews)} ATLAS reports with reviews")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
