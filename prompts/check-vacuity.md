# Goal: is this Lean proof vacuous?

Audit the Lean 4 repository at `$1` for vacuity using the **lean-vacuity-check** skill, and
follow that skill end to end — it is the single source for the protocol (gather facts, run the
kernel `#print axioms` audit, assemble the facts brief, judge soundness / triviality / whether
the Lean is faithful to the paper or weakens it, then emit the report) and the operating posture.
Add `--theorem NAME` / `--include SUBPATH` / `--exclude SUBPATH` from `$2` onward to focus or
scope. Don't stop after the cheap scan.

Report the verdict, the strongest evidence, and the PDF path; state whether the kernel audit ran
and whether faithfulness could be verified; do not overclaim.
