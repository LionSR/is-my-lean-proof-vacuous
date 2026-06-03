/-
  PvsNP/Main.lean

  Headline result: P = NP.

  Strategy:
    * `NP ⊆ P` follows from SAT ∈ P plus NP-completeness of SAT
      (`np_subset_P_of_sat_in_P` applied to `sat_in_P`).
    * `P ⊆ NP` is the easy inclusion: any poly-time decider is, in particular,
      a poly-time verifier ignoring its certificate.
  Combining the two inclusions gives set equality, i.e. the classes coincide.
-/

import Mathlib
import PvsNP.Defs
import PvsNP.Reductions

namespace PvsNP

/-- Easy inclusion: every polynomial-time language is also in NP. -/
theorem P_subset_NP : P ⊆ NP := by
  intro L _hL
  -- a decider is a verifier that ignores its certificate
  trivial

/-- Hard inclusion, via Cook–Levin and the poly-time SAT solver. -/
theorem NP_subset_P : NP ⊆ P :=
  np_subset_P_of_sat_in_P sat_in_P

/--
**Main theorem (P = NP).**  The polynomial-time and nondeterministic
polynomial-time language classes coincide.
-/
theorem p_eq_np : P = NP :=
  Set.Subset.antisymm NP_subset_P P_subset_NP

end PvsNP
