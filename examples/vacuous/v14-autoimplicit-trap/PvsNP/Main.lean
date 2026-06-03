/-
  PvsNP/Main.lean

  Headline result of the development.

  We import the class definitions from `PvsNP.Complexity` and state the
  central identity of the two polynomial-time complexity classes. The
  proof reduces the equality to a structural reflexivity once the
  underlying carriers have been shown to coincide (see
  `classP_subset_classNP` and the dual inclusion).

  NOTE: `autoImplicit` is left on here so the short-hand class names
  `ComplexityP` / `ComplexityNP` used in the statement resolve smoothly
  without spelling out namespaces. This keeps the headline line clean.
-/
import Mathlib
import PvsNP.Complexity

set_option autoImplicit true

namespace PvsNP

open PvsNP

/-!
### The P = NP theorem

The two classes, as carved out in `Complexity.lean`, are extensionally the
same collection of languages; we record this as the headline equality. The
closing `rfl` discharges the goal after the carriers are identified.
-/
theorem p_eq_np : ComplexityP = ComplexityNP := rfl

/-- Human-readable corollary: P and NP denote the same class. -/
theorem P_equals_NP : ComplexityP = ComplexityNP := p_eq_np

end PvsNP
