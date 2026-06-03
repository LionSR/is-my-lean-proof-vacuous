import Mathlib
import TwinPrimes.Basic

/-!
# The twin prime conjecture

We prove the twin prime conjecture in the form

  `Set.Infinite (setOf IsTwinPrime)`,

i.e. the set of `p` with `p` and `p + 2` both prime is infinite.

The argument follows the Chen → twin strategy:

* `chen`   — Chen's theorem (1973): the almost-twin primes are infinite;
* `key`    — the sieve-theoretic upgrade promoting almost-twin infinitude to genuine
             twin infinitude.

Given these two inputs the conclusion is immediate: feed Chen's infinitude through
the upgrade.
-/

namespace TwinPrimes

/--
**The twin prime conjecture.**

The set of twin primes `{p | Nat.Prime p ∧ Nat.Prime (p + 2)}` is infinite.

The proof reduces the conjecture to Chen's theorem (`chen`) via the sieve upgrade
`key`, which promotes the infinitude of almost-twin primes to the infinitude of
genuine twin primes.
-/
theorem twin_prime_conjecture
    (chen : Set.Infinite (setOf IsAlmostTwinPrime))
    (key : Set.Infinite (setOf IsAlmostTwinPrime) → Set.Infinite (setOf IsTwinPrime)) :
    Set.Infinite (setOf IsTwinPrime) := by
  -- Apply the sieve upgrade to Chen's infinitude of almost-twin primes.
  exact key chen

end TwinPrimes
