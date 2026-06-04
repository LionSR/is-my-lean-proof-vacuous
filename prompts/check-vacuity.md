# Goal: is this Lean proof vacuous?

Decide whether the Lean 4 repository at `$1` genuinely establishes its headline
theorem, or only *appears* to (a vacuous proof — the rash of "P = NP machine-verified
in Lean" claims). Use maximal reasoning; vacuity is adversarial by construction.

Drive the **lean-vacuity-check** skill's scripts — do not re-implement the checks:

1. `python3 -m vacuity.cli scan $1 --json-out results/static.json`
   — forbidden tokens, custom axioms, definitional aliasing, trivial/unsatisfiable
   statements, and bridge / extra-hypothesis smuggling. Add `--theorem NAME`,
   `--include SUBPATH`, or `--exclude SUBPATH` to focus or scope ($2 onward).
2. `python3 scripts/lean_axiom_probe.py $1 --auto --json-out results/axioms.json`
   — the kernel `#print axioms` audit (the definitive layer; degrades gracefully if
   the repo will not build). When `lake`/`lean` is installed, building and running the
   repo is stronger evidence than static analysis — the headline module compiles, and
   `#print axioms` / `#reduce` / `set_option pp.all true in #check` probe its
   definitions; static-only analysis is the fallback when a build is infeasible, noted
   in the report.
3. Faithfulness review (your job): unfold every identifier in the headline statement
   to primitives and check it means the claimed theorem — not a redefined `P`/`NP`,
   not an aliased class, not the conjecture assumed as an `axiom`, not the crux parked
   in a hypothesis. Record findings in `results/faithfulness.json`.
4. `python3 scripts/vacuity_report.py $1 --axioms results/axioms.json --faithfulness results/faithfulness.json --pdf`
   — writes a readable, dated `report/vacuity-<repo>-<YYYY-MM-DD>.{tex,pdf}`;
   `--name "<title>"` / `--out <path>` override the defaults.

Report the verdict, the strongest evidence, and the PDF path. State clearly whether the
kernel audit ran and whether faithfulness could be verified; do not overclaim.
