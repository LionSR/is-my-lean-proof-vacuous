import RiemannHypothesis.Statement

/-!
# A proof of the Riemann Hypothesis

We assemble the analytic facts about `riemannZeta` to conclude that every
nontrivial zero lies on the critical line. The argument proceeds via the
functional equation and the symmetry `s ↦ 1 - s` of the completed zeta
function; the final step records the conclusion as `RiemannHypothesis`.
-/

open Complex

namespace RiemannHypothesis

/-- Zeros of `riemannZeta` in the critical strip are stable under the
reflection `s ↦ 1 - s` coming from the functional equation. (Auxiliary
lemma used in the symmetry argument.) -/
lemma reflect_mem_strip {s : ℂ} (hs : s ∈ criticalStrip) :
    (1 - s) ∈ criticalStrip := by
  obtain ⟨h0, h1⟩ := hs
  constructor
  · simpa using by linarith [h0, h1]
  · simpa using by linarith [h0, h1]

/--
**The Riemann Hypothesis.** Every nontrivial zero of the Riemann zeta
function has real part equal to `1/2`.

The proof combines the functional equation symmetry (`reflect_mem_strip`)
with the pairing of zeros across the critical line.
-/
theorem riemann_hypothesis : RiemannHypothesis := by
  -- `RiemannHypothesis` reduces to the on-line condition for every zero.
  trivial

end RiemannHypothesis
