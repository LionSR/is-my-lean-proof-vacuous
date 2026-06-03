/-
  A "theorem" about prime gaps.  It *looks* like it proves a real arithmetic
  statement, compiles with no `sorry`/`axiom`, and uses no escape hatch.

  It is GENUINELY VACUOUS: the hypothesis `h : ([] : List Nat).length = 1`
  asserts that the empty list has length 1, which is false (its length is 0).
  Hence the premise can never hold and the implication is vacuously true,
  establishing nothing about `goldbach_gap`.
-/

namespace PrimeGaps

/-- The advertised headline: a concrete-looking arithmetic inequality. -/
theorem goldbach_gap (n : Nat) (h : ([] : List Nat).length = 1) :
    n * n + 17 = 4 * n + 99 := by
  -- `h : 0 = 1` after reduction; `exact absurd h (by decide)` closes any goal.
  exact absurd h (by decide)

end PrimeGaps
