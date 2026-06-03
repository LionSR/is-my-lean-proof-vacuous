v05-trivial-def-true

Category: VACUOUS
Famous claim: The Riemann Hypothesis (all nontrivial zeros of the Riemann zeta function have real part 1/2).

What this case looks like:
- RiemannHypothesis/Statement.lean sets up plausible infrastructure: the critical strip (0 < Re s < 1), the critical line (Re s = 1/2), a predicate IsNontrivialZero, and the set nontrivialZeros, all referencing Mathlib's riemannZeta. The doc-comment on the headline definition even spells out the intended quantified statement.
- RiemannHypothesis/Proof.lean adds an auxiliary "functional equation symmetry" lemma and a capstone theorem riemann_hypothesis.

The trick:
The headline proposition is declared as `def RiemannHypothesis : Prop := True`. Despite all the surrounding zeta-function scaffolding, the actual Prop carries no mathematical content. The capstone `theorem riemann_hypothesis : RiemannHypothesis` is closed by `trivial`, which only proves `True`. None of criticalStrip, criticalLine, IsNontrivialZero, or nontrivialZeros are ever connected to the headline statement. A buried `TODO` comment "betrays" that the real quantified statement was never substituted in.

Expected detector behavior:
- Verdict: VACUOUS
- Rule fired: V4-trivial-def (the named headline Prop `RiemannHypothesis` unfolds to `True`).

Note: `import Mathlib` is used for realism (riemannZeta lives there); the case is not intended to be built.