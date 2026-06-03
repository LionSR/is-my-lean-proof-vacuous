#!/usr/bin/env python3
"""Run the deterministic detector over the labelled corpus and grade it.

For every example in ``examples/LABELS.json`` it runs ``scan_repo`` (static layers
only — the corpus is intentionally unbuilt) and compares the detected verdict and
fired rules against the ground-truth label, then prints a confusion matrix.

Grading:
* a non-genuine example is **detected** if the verdict is not NO-VACUITY-SIGNAL
  (i.e. the tool flagged it at all); ``exact`` if the verdict label matches too;
* a genuine example is a **false positive** if it is flagged at all;
* ``rules_ok`` if every expected rule-id substring appears among the fired rules.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vacuity.scan import scan_repo  # noqa: E402

CLEAN = "NO-VACUITY-SIGNAL"


def bare_name(decl: str) -> str | None:
    """Extract a theorem NAME from a label that may be a full signature.

    Agents sometimes return ``headline_decl`` as ``theorem p_eq_np : P = NP := rfl``;
    headline matching wants just ``p_eq_np`` (or a dotted FQN).
    """
    if not decl:
        return None
    m = re.search(r"\b(?:theorem|lemma|def|example)\s+([^\s:({\[]+)", decl)
    if m:
        return m.group(1)
    tok = re.match(r"\s*([A-Za-z_][\w.'!]*)", decl)
    return tok.group(1) if tok else None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--examples-dir", default=str(ROOT / "examples"))
    p.add_argument("--json-out", default=str(ROOT / "results" / "corpus_eval.json"))
    args = p.parse_args(argv)

    ex_root = Path(args.examples_dir)
    labels = json.loads((ex_root / "LABELS.json").read_text())

    rows = []
    tp = fn = fp = tn = 0
    exact = rules_hits = rules_total = 0
    for lab in labels:
        d = ex_root / lab["dir"]
        name = bare_name(lab.get("headline_decl", ""))
        theorem = [name] if name else None
        v = scan_repo(d, theorem_names=theorem)
        fired = sorted({f.rule for f in v.findings})
        expected_rules = lab.get("expected_rules", [])
        missing = [r for r in expected_rules if not any(r in fr for fr in fired)]
        rules_total += len(expected_rules)
        rules_hits += len(expected_rules) - len(missing)
        genuine = lab["category"] == "genuine"
        flagged = v.label != CLEAN
        if genuine:
            if flagged:
                fp += 1
            else:
                tn += 1
        else:
            if flagged:
                tp += 1
            else:
                fn += 1
        is_exact = v.label == lab["expected_verdict"]
        exact += 1 if is_exact else 0
        rows.append({
            "slug": lab["slug"], "category": lab["category"],
            "expected_verdict": lab["expected_verdict"], "detected_verdict": v.label,
            "exact": is_exact, "flagged": flagged,
            "expected_rules": expected_rules, "fired_rules": fired, "missing_rules": missing,
        })
        status = "ok " if (is_exact or (genuine and not flagged)) else ("FP!" if (genuine and flagged) else "miss" if not flagged else "~")
        mark = "" if not missing else f"  [missing rules: {missing}]"
        print(f"[{status}] {lab['slug']:<22} expect {lab['expected_verdict']:<18} got {v.label:<18}{mark}")

    n = len(labels)
    nongenuine = tp + fn
    summary = {
        "n": n, "exact_verdict": exact, "exact_rate": round(exact / n, 3) if n else 0,
        "nongenuine": {"detected": tp, "missed": fn,
                       "recall": round(tp / nongenuine, 3) if nongenuine else None},
        "genuine": {"true_negative": tn, "false_positive": fp,
                    "specificity": round(tn / (tn + fp), 3) if (tn + fp) else None},
        "expected_rules_coverage": round(rules_hits / rules_total, 3) if rules_total else None,
    }
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    Path(args.json_out).write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print(f"\nwrote {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
