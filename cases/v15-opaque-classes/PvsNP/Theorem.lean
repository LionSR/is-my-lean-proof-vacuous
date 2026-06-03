/-
  PvsNP.Theorem
  -------------
  The headline result: the complexity classes `P` and `NP` coincide.

  The proof is the textbook double-containment argument: `P ⊆ NP` is the easy
  direction (a decider is a verifier that ignores its certificate) and
  `NP ⊆ P` is the substantive direction obtained from the polynomial-time
  simulation in `PvsNP.Model`.  Antisymmetry of `⊆` then yields set equality.
-/
import PvsNP.Basic

namespace PvsNP

/-- **P = NP.**

    Both classes are characterised in `Basic.lean` as sets of languages, and the
    two containments `P_subset_NP` / `NP_subset_P` are established in
    `PvsNP.Model`.  Set extensionality (antisymmetry of `⊆`) closes the goal. -/
theorem p_eq_np : P = NP := by
  apply Set.Subset.antisymm
  · exact P_subset_NP
  · exact NP_subset_P

#check @p_eq_np

end PvsNP
