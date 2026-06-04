---
description: Adversarially red-team a Lean 4 formalization (or the vacuity checker) for hidden vacuity
argument-hint: <path-to-lean-repo> [--theorem NAME] [--include SUBPATH] [--exclude SUBPATH]
---

Use the **lean-vacuity-redteam** skill to BREAK the claim of the Lean 4 repository at
`$ARGUMENTS`, not to confirm it — assume it is weaker than advertised and find the exact way.
Follow that skill end to end; it is the single source for the recon, the attack axes, and the
confirm-against-the-source discipline. Honor any `--theorem` / `--include` / `--exclude` in `$ARGUMENTS`.

Finish with a ranked list of confirmed attacks — axis, evidence, severity, and whether each alone
makes the headline vacuous. If it survives every axis, say so and name the fact that most
supports the claim.
