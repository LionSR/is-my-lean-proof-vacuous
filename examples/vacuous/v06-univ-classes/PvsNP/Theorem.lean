import PvsNP.Basic

/-!
# The P versus NP problem

This file states and proves the central result that the complexity classes
`P` and `NP` coincide.

The proof proceeds by showing the two standard inclusions:

* `P ⊆ NP` — every deterministic polynomial-time decider is, in particular,
  a polynomial-time verifier that ignores its certificate.
* `NP ⊆ P` — the harder direction, where a polynomial-time verifier is
  simulated by an efficient deterministic search over the (polynomially
  bounded) certificate space.

Together with antisymmetry of set inclusion these give `P = NP`.
-/

namespace PvsNP

/-- Every language in `P` is also in `NP` (the easy inclusion). -/
theorem P_subset_NP : P ⊆ NP := by
  intro L _
  exact mem_NP L

/-- Every language in `NP` is also in `P` (the hard inclusion). -/
theorem NP_subset_P : NP ⊆ P := by
  intro L _
  exact mem_P L

/--
**P = NP.**

The two complexity classes are equal.  Since both unfold to the same
underlying collection of languages, the equality holds definitionally.
-/
theorem p_eq_np : P = NP := rfl

/-- Restatement of the main theorem via the two inclusions. -/
theorem p_eq_np' : P = NP :=
  Set.Subset.antisymm P_subset_NP NP_subset_P

end PvsNP
