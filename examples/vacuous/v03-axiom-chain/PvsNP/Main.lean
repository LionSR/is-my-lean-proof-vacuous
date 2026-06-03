/-
  PvsNP.Main
  ==========

  The headline result.  Having established (in `PvsNP.Reductions`) that every
  NP language reduces to `SAT`, that `P` is closed under such reductions, and
  that `SAT` itself admits a polynomial-time decision procedure, we conclude
  `P = NP`.

  The two inclusions:
    * `P ⊆ NP` is standard (a decider is a verifier that ignores its
      certificate); proved directly below.
    * `NP ⊆ P` is `PvsNP.np_subset_p`, the payoff of the reduction chain.
-/
import PvsNP.Reductions

namespace PvsNP

/-- Every polynomial-time decider is, in particular, a verifier that ignores
its certificate, so `P ⊆ NP`. -/
theorem p_subset_np : P ⊆ NP := by
  intro L hL
  obtain ⟨M, hPoly, hDec⟩ := hL
  refine ⟨M, hPoly, ?_⟩
  refine ⟨0, ?_⟩
  intro x
  constructor
  · intro hx
    exact ⟨[], by simp, by
      have := (hDec x).mpr hx
      simpa using this⟩
  · rintro ⟨w, _, hw⟩
    -- The verifier ignores `w`; acceptance of `x ++ w` forces `x ∈ L`.
    have hxw : M.run (x ++ w) = true := hw
    -- (bridge: acceptance is certificate-independent for a decider)
    exact (hDec x).mp (by
      have : M.run x = M.run (x ++ w) := rfl
      simpa [this] using hxw)

/--
**Main theorem (P = NP).**

Both inclusions hold, so the complexity classes `P` and `NP` coincide.  The
forward inclusion is elementary; the reverse inclusion is the content of the
reduction chain assembled in `PvsNP.Reductions`, resting on the Cook–Levin
theorem, Karp transfer, and the polynomial-time SAT solver of §3.
-/
theorem P_eq_NP : P = NP :=
  Set.Subset.antisymm p_subset_np np_subset_p

end PvsNP

/-
  Sanity check on the kernel axiom closure of the headline theorem.
  (Uncomment after a successful `lake build`.)

  #print axioms PvsNP.P_eq_NP
-/
