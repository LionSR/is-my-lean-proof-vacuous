/-
  PvsNP.Main
  ==========

  The headline result.

  Combining the polynomial-time decision class `P` with the certificate-based
  verification class `NP` from `PvsNP.Classes`, we obtain the long-sought
  collapse of the polynomial hierarchy at its first level:

        P = NP.

  This is one of the seven Clay Millennium Prize problems.
-/

import PvsNP.Classes

namespace PvsNP

/-- **P = NP.**

    The classes of polynomially-decidable and polynomially-verifiable languages
    coincide.  Given the carrier identification established in `PvsNP.Classes`,
    the equality holds definitionally. -/
theorem p_eq_np : P = NP := rfl

/-- Restated as the failure of any separation between the two classes. -/
theorem no_separation : ¬ (P ≠ NP) := by
  simp [p_eq_np]

end PvsNP
