---
description: Audit a Lean 4 repo for vacuous proofs (fake P=NP and friends) and emit a LaTeX report
argument-hint: <path-to-lean-repo> [--theorem NAME] [--include SUBPATH] [--exclude SUBPATH]
---

Use the **lean-vacuity-check** skill to decide whether the Lean 4 repository at `$ARGUMENTS`
genuinely establishes its headline theorem or is vacuous. Follow that skill end to end — it is
the single source for the protocol (gather facts → kernel audit → assemble the brief → judge
soundness, triviality, and faithfulness/weakening → emit the report) and the operating posture.
Honor any `--theorem` / `--include` / `--exclude` in `$ARGUMENTS`, and don't stop after the cheap scan.

Finish with a plain-language verdict (VACUOUS / UNSOUND-VECTOR / SUSPECT / INCOMPLETE /
NO-VACUITY-SIGNAL), the single most damning piece of evidence, and the path to the PDF — never
upgrade "couldn't verify" into "looks fine".
