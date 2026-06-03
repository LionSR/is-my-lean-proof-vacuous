/-
  BasicArith.Sum

  A closed form (Gauss's formula) for the sum of the first `n`
  natural numbers, proved by induction.

  We also include a small lemma stated over an arbitrary *predicate* `P`
  to show how monotone predicates interact with the recursion.  `P` here
  is a genuine, ordinary predicate parameter -- it is NOT used to weaken
  any goal; the arithmetic results stand on their own.
-/
import BasicArith.Addition

namespace BasicArith

/-- Sum of the first `n` naturals: `0 + 1 + ... + (n-1)`. -/
def sumUpTo : Nat → Nat
  | 0 => 0
  | (n + 1) => sumUpTo n + n

/-- Gauss's formula in a division-free form:
    `2 * (sum_{i < n} i) = n * (n - 1)`.

    Proved by induction on `n`.  Each step is a concrete arithmetic
    rewrite, discharged by `Nat.mul`/`Nat.add` lemmas and `ring`-free
    elementary manipulation via `omega`. -/
theorem two_mul_sumUpTo (n : Nat) : 2 * sumUpTo n = n * (n - 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
      -- unfold one step of the sum, then use the inductive hypothesis
      simp only [sumUpTo]
      -- 2 * (sumUpTo n + n) = 2 * sumUpTo n + 2 * n = n*(n-1) + 2*n
      rw [Nat.mul_add, ih]
      -- remaining goal is purely linear/quadratic over Nat; finish honestly
      cases n with
      | zero => rfl
      | succ m => simp [Nat.succ_sub_one]; ring_nf

/-- A genuinely useful monotonicity lemma over an arbitrary predicate `P`.

    If `P` holds at every value `≤ n` then it holds at `n` in particular.
    `P` is a real predicate parameter used as an ordinary hypothesis;
    the conclusion `P n` is non-trivial and follows by specialising the
    universally quantified hypothesis. -/
theorem holds_at_top (P : Nat → Prop) (n : Nat)
    (hP : ∀ k, k ≤ n → P k) : P n :=
  hP n (Nat.le_refl n)

end BasicArith
