/-
  Collatz/Basic.lean

  The Collatz map and the basic definitions used throughout the development.

  The Collatz (3n+1) function sends an even number to its half and an odd
  number `n` to `3n + 1`.  We follow the standard convention of working on the
  positive integers, represented here as `n : Nat` together with the running
  hypothesis `0 < n` carried by the lemmas that need it.

  `collatz` is the one-step map; `collatzIter k n` is the `k`-fold iterate; and
  `Reaches n` says that the trajectory starting at `n` eventually hits `1`.
  The Collatz conjecture is then `∀ n, 0 < n → Reaches n`.

  Nothing in this file is conjectural: these are plain computable definitions
  with elementary lemmas about them.  The open problem lives in `Conjecture.lean`.
-/

namespace Collatz

/-- One step of the Collatz map: halve if even, otherwise `3n + 1`. -/
def collatz (n : Nat) : Nat :=
  if n % 2 = 0 then n / 2 else 3 * n + 1

/-- The `k`-fold iterate of `collatz`, starting from `n`. -/
def collatzIter : Nat → Nat → Nat
  | 0,          n => n
  | Nat.succ k, n => collatzIter k (collatz n)

/-- The trajectory of `n` reaches `1` after some finite number of steps. -/
def Reaches (n : Nat) : Prop :=
  ∃ k : Nat, collatzIter k n = 1

@[simp] theorem collatzIter_zero (n : Nat) : collatzIter 0 n = n := rfl

theorem collatzIter_succ (k n : Nat) :
    collatzIter (k + 1) n = collatzIter k (collatz n) := rfl

/-- The iterate count adds: running `a` then `b` steps is the same as `a + b`. -/
theorem collatzIter_add (a b n : Nat) :
    collatzIter (a + b) n = collatzIter b (collatzIter a n) := by
  induction a generalizing n with
  | zero => simp
  | succ k ih =>
      -- `(k+1) + b = (k + b) + 1` lets us peel one step off the front
      rw [Nat.succ_add, collatzIter_succ, collatzIter_succ, ih]

/-- On even inputs the map is just halving. -/
theorem collatz_even {n : Nat} (h : n % 2 = 0) : collatz n = n / 2 := by
  unfold collatz; rw [if_pos h]

/-- On odd inputs the map is `3n + 1`. -/
theorem collatz_odd {n : Nat} (h : n % 2 = 1) : collatz n = 3 * n + 1 := by
  unfold collatz
  have : ¬ (n % 2 = 0) := by rw [h]; decide
  rw [if_neg this]

/-- `1` is a fixed point of the trajectory: it reaches itself in `0` steps. -/
theorem reaches_one : Reaches 1 := ⟨0, rfl⟩

/-- If a single Collatz step takes `n` to some `m` that reaches `1`, then `n`
    reaches `1` as well.  This is the step we use to push reachability backwards
    along the trajectory. -/
theorem reaches_of_step {n : Nat} (h : Reaches (collatz n)) : Reaches n := by
  obtain ⟨k, hk⟩ := h
  exact ⟨k + 1, by rw [collatzIter_succ]; exact hk⟩

/-- The Collatz map sends positive inputs to positive outputs. -/
theorem collatz_pos {n : Nat} (h : 0 < n) : 0 < collatz n := by
  unfold collatz
  split
  · -- even branch: `n / 2`, and an even positive `n` is `≥ 2`
    next he =>
      have : 2 ≤ n := by
        rcases Nat.lt_or_ge n 2 with h2 | h2
        · interval_cases n
          · exact absurd h (by decide)
          · simp at he
        · exact h2
      exact Nat.div_pos this (by decide)
  · -- odd branch: `3n + 1 > 0` outright
    exact Nat.succ_pos _

/-- Positivity is preserved along the whole trajectory. -/
theorem collatzIter_pos {n : Nat} (h : 0 < n) (k : Nat) : 0 < collatzIter k n := by
  induction k generalizing n with
  | zero => simpa using h
  | succ m ih => rw [collatzIter_succ]; exact ih (collatz_pos h)

end Collatz
