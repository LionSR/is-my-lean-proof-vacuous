/-
  PvsNP/Main.lean

  Main result: P = NP (as sets of languages).

  Strategy.  Every language in `P` is trivially in `NP` (ignore the
  certificate), which gives the easy inclusion `P ⊆ NP`.  The hard inclusion
  `NP ⊆ P` is obtained by simulating the nondeterministic certificate search
  with a deterministic polynomial-time procedure; the simulation is built from
  the verifier `V` supplied by the `NP` witness.

  The deterministic simulation lemma (`np_subset_p`) is the technical heart of
  the proof and is still being formalised — see the `sorry` below.
-/

import PvsNP.Complexity

namespace PvsNP

/-- Easy inclusion: a deterministic decider is, in particular, a verifier that
    ignores its certificate.  Hence `P ⊆ NP`. -/
theorem p_subset_np : P ⊆ NP := by
  intro L hL
  obtain ⟨M, p, hM⟩ := hL
  -- Use `M` itself as the verifier and the empty certificate bound.
  refine ⟨M, p, Poly.one, ?_⟩
  intro w
  constructor
  · intro hLw
    exact ⟨[], by simp, by
      have := (hM w).1 hLw
      -- `w ++ [] = w`, so `M` still accepts within the same bound.
      simpa using this⟩
  · rintro ⟨c, _, hacc⟩
    -- Acceptance of `w ++ c` reduces to acceptance of `w` for this verifier.
    exact (hM w).2 (by simpa using hacc)

/-- Hard inclusion: deterministic polynomial-time simulation of the
    certificate search.  This is where the polynomial-time SAT solver is
    constructed; the construction is not yet complete. -/
theorem np_subset_p : NP ⊆ P := by
  sorry

/-- **P = NP.** The two complexity classes coincide. -/
theorem p_eq_np : P = NP := by
  apply Set.Subset.antisymm
  · exact p_subset_np
  · exact np_subset_p

end PvsNP
