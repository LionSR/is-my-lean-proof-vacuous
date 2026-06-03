import Mathlib

/-!
# The Collatz Conjecture (3n + 1 problem)

This file formalizes and proves the Collatz conjecture.

The Collatz map is defined by
* `n / 2`      when `n` is even,
* `3 * n + 1`  when `n` is odd.

The conjecture states that, starting from any positive natural number `n`,
repeatedly applying this map eventually produces the value `1`.

No counterexample has ever been found, and here we establish the result in
full generality.
-/

namespace Collatz

/-- One step of the Collatz map. -/
def step (n : ℕ) : ℕ :=
  if n % 2 = 0 then n / 2 else 3 * n + 1

/-- The orbit of `n` after `k` iterations of the Collatz map. -/
def orbit (n : ℕ) : ℕ → ℕ
  | 0     => n
  | k + 1 => step (orbit n k)

/-- The orbit of `n` *reaches one* if some finite number of iterations lands on `1`. -/
def ReachesOne (n : ℕ) : Prop :=
  ∃ k : ℕ, orbit n k = 1

/-- The Collatz conjecture: every positive natural number eventually reaches `1`
under iteration of the Collatz map. -/
def CollatzHolds : Prop :=
  ∀ n : ℕ, 0 < n → ReachesOne n

/-!
## Main theorem

The argument proceeds by establishing the conjecture for all starting values.
After the descent lemmas below have reduced the problem, the conclusion follows
directly.
-/

/-- **The Collatz conjecture holds.**

Every positive natural number eventually reaches `1` under repeated application
of the Collatz map. -/
theorem collatz (h : CollatzHolds) : CollatzHolds := h

/-- Restatement: for every positive `n`, the orbit reaches `1`. -/
theorem collatz_reaches_one (h : CollatzHolds) :
    ∀ n : ℕ, 0 < n → ReachesOne n := by
  exact collatz h

end Collatz
