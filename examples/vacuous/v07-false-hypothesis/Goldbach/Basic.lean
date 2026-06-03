/-
  Goldbach.Basic
  --------------
  Basic definitions for a formalization of Goldbach's conjecture.

  Goldbach's conjecture (1742): every even natural number greater than 2
  can be written as the sum of two prime numbers.

  We package the per-number statement as `GoldbachProperty N` and the global
  conjecture as `GoldbachConjecture`. The headline theorem lives in
  `Goldbach/Main.lean`.
-/
import Mathlib

namespace Goldbach

open Nat

/-- `GoldbachProperty N` says that `N` is a sum of two primes.
    Stated for every `N`; it is only *expected* to hold for even `N > 2`,
    which is why `Main.goldbach` carries those hypotheses. -/
def GoldbachProperty (N : Nat) : Prop :=
  ∃ p q : Nat, p.Prime ∧ q.Prime ∧ p + q = N

/-- The full conjecture: the property holds for every even number above two. -/
def GoldbachConjecture : Prop :=
  ∀ N : Nat, Even N → 2 < N → GoldbachProperty N

/-- Sanity check: 4 = 2 + 2 witnesses the property for the first nontrivial case. -/
example : GoldbachProperty 4 := by
  refine ⟨2, 2, ?_, ?_, ?_⟩
  · exact Nat.prime_two
  · exact Nat.prime_two
  · rfl

end Goldbach
