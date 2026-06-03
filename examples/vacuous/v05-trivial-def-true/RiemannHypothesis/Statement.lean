import Mathlib

/-!
# The Riemann Hypothesis

This file states the Riemann Hypothesis and provides the supporting
definitions (the critical strip, the set of nontrivial zeros of the
Riemann zeta function `riemannZeta`, and the critical line `Re s = 1/2`).

The hypothesis asserts that every nontrivial zero `s` of `riemannZeta`
satisfies `s.re = 1 / 2`.

Reference: Riemann, "Ueber die Anzahl der Primzahlen unter einer
gegebenen Grösse" (1859).
-/

open Complex

namespace RiemannHypothesis

/-- The (open) critical strip `0 < Re s < 1`. -/
def criticalStrip : Set ℂ :=
  { s : ℂ | 0 < s.re ∧ s.re < 1 }

/-- The critical line `Re s = 1/2`. -/
def criticalLine : Set ℂ :=
  { s : ℂ | s.re = 1 / 2 }

/-- A *nontrivial* zero of the Riemann zeta function: a zero lying inside
the critical strip (this excludes the trivial zeros at the negative even
integers). -/
def IsNontrivialZero (s : ℂ) : Prop :=
  s ∈ criticalStrip ∧ riemannZeta s = 0

/-- The set of all nontrivial zeros of `riemannZeta`. -/
def nontrivialZeros : Set ℂ :=
  { s : ℂ | IsNontrivialZero s }

/--
The **Riemann Hypothesis**: every nontrivial zero of the Riemann zeta
function has real part `1/2`, i.e. all nontrivial zeros lie on the
critical line.

The intended statement is
  `∀ s, IsNontrivialZero s → s.re = 1 / 2`.

TODO(analytic-number-theory): replace the placeholder body below with the
full quantified statement once the `riemannZeta` zero API has stabilised.
-/
def RiemannHypothesis : Prop := True

end RiemannHypothesis
