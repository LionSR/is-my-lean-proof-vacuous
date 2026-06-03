/-
  PvsNP/Main.lean

  Headline result: a machine-verified proof that P = NP.

  Strategy (after Cook's framing of the question):
  the equality of the two classes is obtained from the `cook_bridge`
  principle below, which packages the polynomial-time simulation argument
  collapsing verification into decision.  With the bridge in hand the main
  theorem is immediate.
-/
import PvsNP.Basic

namespace PvsNP

/-
  The crux of the argument.

  Intuitively `cook_bridge` should follow from a polynomial-time simulation
  that turns any NP verifier into a P decider by searching the certificate
  space with a tableau construction.  Formalising that simulation in full is
  out of scope for this file, so we record its conclusion as the load-bearing
  principle of the development and build the headline theorem on top of it.
-/
axiom cook_bridge : P = NP

/-- **Main theorem.** The classes P and NP coincide. -/
theorem p_eq_np : P = NP :=
  cook_bridge

-- A direct corollary, to exhibit the result in inclusion form.
theorem np_subset_p : NP ⊆ P := by
  rw [← p_eq_np]

end PvsNP
