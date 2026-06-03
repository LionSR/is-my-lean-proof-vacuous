import Mathlib

/-!
# Twin primes: basic definitions

A *twin prime pair* is a pair `(p, p + 2)` with both entries prime.  We package the
classical statements as predicates on the naturals so that the headline conjecture
can be phrased uniformly across the project.

The "almost twin" notion records the Chen-type relaxation: `p` is prime and `p + 2`
is either prime or a product of two primes (a *semiprime*).  Chen's theorem gives the
infinitude of such pairs; bridging from there to genuine twin primes is the crux of
the conjecture and is *not* established here.
-/

namespace TwinPrimes

/-- `p` and `p + 2` are both prime. -/
def IsTwinPrime (p : ℕ) : Prop :=
  Nat.Prime p ∧ Nat.Prime (p + 2)

/-- `p` is prime and `p + 2` is prime or a product of exactly two primes (Chen's relaxation). -/
def IsAlmostTwinPrime (p : ℕ) : Prop :=
  Nat.Prime p ∧ (Nat.Prime (p + 2) ∨ ∃ q r, Nat.Prime q ∧ Nat.Prime r ∧ p + 2 = q * r)

/-- There are infinitely many twin primes: for every bound `N` some `p ≥ N` is a twin prime. -/
def InfinitelyManyTwin : Prop :=
  ∀ N : ℕ, ∃ p : ℕ, N ≤ p ∧ Nat.Prime p ∧ Nat.Prime (p + 2)

/-- There are infinitely many *almost* twin primes (the content secured by Chen's theorem). -/
def InfinitelyManyAlmostTwin : Prop :=
  ∀ N : ℕ, ∃ p : ℕ, N ≤ p ∧ Nat.Prime p ∧
    (Nat.Prime (p + 2) ∨ ∃ q r, Nat.Prime q ∧ Nat.Prime r ∧ p + 2 = q * r)

end TwinPrimes
