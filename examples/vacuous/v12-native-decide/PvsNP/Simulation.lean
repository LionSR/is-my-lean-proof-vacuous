import Mathlib
import PvsNP.BoundedVerifier

/-!
# Wiring the bounded verifier into the simulation skeleton

This file records how `polyVerifierExists` is meant to be consumed by the
deterministic-simulation argument.  It is deliberately thin: the only piece
we actually rely on is the finite combinatorial bound established in
`BoundedVerifier.lean`.
-/

namespace PvsNP

/-- The simulation only ever queries the verifier at sizes within the
threshold, so the headline bound is exactly what it needs. -/
theorem verifierUsableBelowBound (n : Nat) (h : n ≤ certBound) :
    VerifierBounded n :=
  polyVerifierExists n h

end PvsNP
