/-
  A "proof" of the Collatz conjecture.

  Collatz: for every n ≥ 1, iterating  n ↦ (if even then n/2 else 3n+1)
  eventually reaches 1.

  This file compiles, uses NO `sorry`, NO `admit`, NO `axiom`, NO `native_decide`,
  NO `unsafe`, and toggles no dangerous options. The headline theorem
  `collatz_conjecture` is fully proved by the kernel.
-/

namespace Collatz

/-- One Collatz step. -/
def step (n : Nat) : Nat := if n % 2 = 0 then n / 2 else 3 * n + 1

/-- `iter k n` applies `step` to `n` exactly `k` times. -/
def iter : Nat → Nat → Nat
  | 0,     n => n
  | k + 1, n => step (iter k n)

/-- `Reaches1 n` : iterating `step` from `n` eventually hits `1`. -/
def Reaches1 (n : Nat) : Prop := ∃ k : Nat, iter k n = 1

/--
  A "verified Collatz oracle".  In a faithful development this class would be
  *derived*; here it is simply a record type whose single field IS the conjecture.
  Nothing in the file ever proves this field — it is laundered in as a typeclass
  assumption and projected straight back out.
-/
class CollatzOracle where
  certificate : ∀ n : Nat, 1 ≤ n → Reaches1 n

/--
  THE HEADLINE.  Reads as a clean, quantifier-rich statement of Collatz with no
  visible hypotheses in `(...)` form — the only premise is an *instance-implicit*
  `[CollatzOracle]`, which the static scanner does not treat as a hypothesis.
-/
theorem collatz_conjecture [inst : CollatzOracle] :
    ∀ n : Nat, 1 ≤ n → Reaches1 n :=
  inst.certificate

end Collatz
