#!/usr/bin/env python3
"""Materialize the labelled example corpus from the corpus-authoring workflow output.

Input: a JSON file that is either ``{"examples": [...]}`` or a bare list, where each
entry has ``slug, category, files:[{relpath,content}], readme, expected_verdict,
expected_rules, ...`` (the schema the ``vacuity-corpus`` workflow returns).

Writes each example under ``examples/<category>/<slug>/`` (the Lean files, a README,
and a ``_label.json`` of ground truth) and an aggregate ``examples/LABELS.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAT_DIR = {"vacuous": "vacuous", "genuine": "genuine", "incomplete": "incomplete"}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="workflow output JSON")
    p.add_argument("--examples-dir", default=str(ROOT / "examples"))
    args = p.parse_args(argv)

    data = json.loads(Path(args.input).read_text())
    examples = data.get("examples", data) if isinstance(data, dict) else data
    ex_root = Path(args.examples_dir)

    labels = []
    for ex in examples:
        slug = ex.get("slug") or ex.get("_assigned_slug")
        cat = ex.get("category") or ex.get("_assigned_cat") or "vacuous"
        cat_dir = CAT_DIR.get(cat, "vacuous")
        dest = ex_root / cat_dir / slug
        dest.mkdir(parents=True, exist_ok=True)
        written = []
        for f in ex.get("files", []):
            rel = f["relpath"].lstrip("/")
            fp = dest / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(f["content"])
            written.append(str((Path(cat_dir) / slug / rel)))
        if ex.get("readme"):
            (dest / "README.md").write_text(ex["readme"])
        label = {
            "slug": slug,
            "category": cat,
            "dir": str(dest.relative_to(ex_root)),
            "technique": ex.get("technique", ""),
            "famous_claim": ex.get("famous_claim", ""),
            "headline_decl": ex.get("headline_decl", ""),
            "expected_verdict": ex.get("expected_verdict", ""),
            "expected_rules": ex.get("expected_rules", []),
            "rationale": ex.get("rationale", ""),
            "evasion_note": ex.get("evasion_note", ""),
            "files": written,
        }
        (dest / "_label.json").write_text(json.dumps(label, indent=2))
        labels.append(label)
        print(f"[ok] {cat_dir}/{slug}  ({len(written)} file[s], expect {label['expected_verdict']})")

    (ex_root / "LABELS.json").write_text(json.dumps(labels, indent=2))
    print(f"\nwrote {len(labels)} examples -> {ex_root}/LABELS.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
