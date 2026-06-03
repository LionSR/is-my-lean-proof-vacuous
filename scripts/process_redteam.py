#!/usr/bin/env python3
"""Process the red-team workflow output into report data + preserved attack cases.

Input: the workflow task-output JSON (``{... "result": {"findings": [...]}}``) or a
bare ``{"findings": [...]}``. Writes:
  * ``results/redteam.json``      — summarized rows for the report table;
  * ``results/redteam_full.json`` — the full findings;
  * ``examples/adversarial/<slug>/`` — preserved Lean for confirmed evasions / FPs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def outcome_of(f: dict) -> str:
    kind, conf = f.get("kind"), bool(f.get("confirmed"))
    if kind == "evasion":
        return "FALSE NEGATIVE (evaded)" if conf else "caught (no gap)"
    if kind == "false_positive":
        return "FALSE POSITIVE" if conf else "no false positive"
    if kind == "code_bug":
        return "BUG confirmed" if conf else "review note"
    return "unknown"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    args = p.parse_args(argv)
    raw = json.loads(Path(args.input).read_text())
    if "result" in raw and isinstance(raw["result"], dict):
        raw = raw["result"]
    findings = raw.get("findings", raw if isinstance(raw, list) else [])

    rows = []
    adv = ROOT / "examples" / "adversarial"
    for f in findings:
        slug = f.get("slug") or f.get("_slug", "unknown")
        rows.append({
            "slug": slug, "kind": f.get("kind", f.get("_kind", "")),
            "target_layer": f.get("target_layer", ""),
            "outcome": outcome_of(f), "confirmed": bool(f.get("confirmed")),
            "severity": f.get("severity", ""), "title": f.get("title", ""),
            "note": (f.get("title", "") + " — " + f.get("suggested_fix", ""))[:300],
        })
        # preserve confirmed attack source
        if f.get("confirmed") and f.get("lean_files"):
            dest = adv / slug
            dest.mkdir(parents=True, exist_ok=True)
            for lf in f["lean_files"]:
                fp = dest / lf["relpath"].lstrip("/")
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(lf["content"])
            (dest / "_attack.json").write_text(json.dumps(f, indent=2))

    summary = {
        "n": len(rows),
        "evasions_confirmed": sum(1 for r in rows if r["kind"] == "evasion" and r["confirmed"]),
        "false_positives_confirmed": sum(1 for r in rows if r["kind"] == "false_positive" and r["confirmed"]),
        "bugs_confirmed": sum(1 for r in rows if r["kind"] == "code_bug" and r["confirmed"]),
    }
    (ROOT / "results" / "redteam.json").write_text(json.dumps({"summary": summary, "findings": rows}, indent=2))
    (ROOT / "results" / "redteam_full.json").write_text(json.dumps(findings, indent=2))
    print(json.dumps(summary, indent=2))
    for r in rows:
        print(f"  [{r['outcome']:<24}] {r['slug']:<24} {r['target_layer']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
