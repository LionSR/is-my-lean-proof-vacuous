# Goal: red-team this Lean formalization for hidden vacuity

BREAK the claim of the Lean 4 repository at `$1`, not confirm it — assume it is weaker than
advertised and find the exact way. Use the **lean-vacuity-redteam** skill and follow it end to
end; it is the single source for the recon, the attack axes (weakening vs the paper first), and
the confirm-against-the-source discipline. Add `--theorem` / `--include` / `--exclude` from `$2` onward.

Report a ranked list of confirmed attacks — axis, evidence, severity, and whether each alone
makes the headline vacuous. If it survives every axis, say so and name the supporting fact.
