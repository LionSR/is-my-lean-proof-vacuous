---
description: Audit a Lean 4 repo for vacuous proofs (fake P=NP and friends) and emit a LaTeX report
argument-hint: <path-to-lean-repo> [--theorem NAME] [--include SUBPATH] [--exclude SUBPATH]
---

Use the **lean-vacuity-check** skill to determine whether the Lean repository at
`$ARGUMENTS` genuinely establishes its headline theorem, or is vacuous.

Think at maximum budget — vacuity is adversarial. Then run the full pipeline:

1. **Deterministic scan** — `python3 -m vacuity.cli scan $ARGUMENTS --json-out results/static.json`
   (honor any `--theorem` / `--include` / `--exclude` the user passed in `$ARGUMENTS`).
2. **Kernel axiom audit** — `python3 scripts/lean_axiom_probe.py $ARGUMENTS --auto --json-out results/axioms.json`
   (the definitive layer). When `lake`/`lean` is installed, building and running the repo
   — the headline module compiling, and `#print axioms` / `#reduce` probing its
   definitions — is stronger evidence; static-only analysis is the fallback when a build
   is infeasible, noted in the report.
3. **Faithfulness review (your reasoning)** — unfold every identifier in the headline
   statement to primitives and judge whether it actually means the claimed theorem
   (redefined `P`/`NP`/"polynomial time"? aliased classes? the conjecture assumed as an
   axiom? content parked in hypotheses/bridges?). Write findings to
   `results/faithfulness.json`.
4. **Report** — `python3 scripts/vacuity_report.py $ARGUMENTS --axioms results/axioms.json --faithfulness results/faithfulness.json --pdf`
   (writes a readable, dated `report/vacuity-<repo>-<YYYY-MM-DD>.{tex,pdf}`;
   `--name "<title>"` / `--out <path>` override the defaults).

Finish with a plain-language verdict (VACUOUS / UNSOUND-VECTOR / SUSPECT / INCOMPLETE /
NO-VACUITY-SIGNAL), the single most damning piece of evidence, and the path to the PDF.
Never upgrade "couldn't verify" into "looks fine".
