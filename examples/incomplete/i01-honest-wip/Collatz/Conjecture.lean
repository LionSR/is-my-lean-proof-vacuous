/-
  Collatz/Conjecture.lean

  The Collatz conjecture: every positive integer reaches `1` under iteration of
  the Collatz map.

      ∀ n, 0 < n → Reaches n

  Status: WORK IN PROGRESS.

  The plan is the usual descent argument: assign to each `n` a measure that
  strictly decreases along the trajectory until it bottoms out at `1`, then run
  well-founded recursion on that measure.  The bookkeeping around the measure
  (`reaches_of_step`, the power-of-two base cases) is in place.  The single
  remaining obligation is the descent lemma `eventually_descends`: that from any
  `n > 1` the trajectory eventually reaches a value strictly below `n`.

  That lemma is exactly the hard, open core of the Collatz problem — no
  elementary descent measure is known — so it is left as a clearly marked
  `sorry`.  Everything else below is a complete, honest proof *modulo* that one
  lemma.  This file is not claimed to prove the conjecture.
-/

import Collatz.Basic

namespace Collatz

/-- Powers of two reach `1` by repeated halving.  This is the family of base
    cases that the descent eventually lands in, and it is fully proved. -/
theorem reaches_pow_two : ∀ k : Nat, Reaches (2 ^ k) := by
  intro k
  induction k with
  | zero => simpa using reaches_one
  | succ m ih =>
      -- `2^(m+1)` is even and halves to `2^m`, which reaches `1` by `ih`.
      apply reaches_of_step
      have hpos : 0 < 2 ^ m := Nat.pos_pow_of_pos m (by decide)
      have heven : (2 ^ (m + 1)) % 2 = 0 := by
        rw [pow_succ]; simp [Nat.mul_mod_left, Nat.mul_comm]
      rw [collatz_even heven, pow_succ]
      -- `2^m * 2 / 2 = 2^m`
      rw [Nat.mul_div_cancel _ (by decide : 0 < 2)]
      exact ih

/--
  Descent lemma.  From any `n > 1`, the trajectory reaches some value strictly
  smaller than `n` after finitely many steps:

      ∀ n, 1 < n → ∃ k, 0 < k ∧ collatzIter k n < n

  This is the genuine heart of the Collatz conjecture.  No elementary,
  unconditional descent measure is known, and a real proof here would constitute
  a solution to the open problem.  It is therefore left as an explicit `sorry`.

  TODO(WIP): prove `eventually_descends`. This is the open part of the project;
  the surrounding `collatz_reaches_one` is finished modulo this lemma.
-/
theorem eventually_descends (n : Nat) (hn : 1 < n) :
    ∃ k : Nat, 0 < k ∧ collatzIter k n < n := by
  sorry

/--
  **Collatz conjecture.**  Every positive integer reaches `1`.

  Proof outline (complete once `eventually_descends` is supplied): strong
  induction on `n`.  For `n = 1` use `reaches_one`.  For `n > 1`, `eventually_descends`
  produces an `m = collatzIter k n < n`; the induction hypothesis gives
  `Reaches m`, and `collatzIter_add` plus repeated `reaches_of_step` lift it back
  to `Reaches n`.
-/
theorem collatz_reaches_one : ∀ n : Nat, 0 < n → Reaches n := by
  intro n
  induction n using Nat.strong_induction_on with
  | _ n ih =>
    intro hpos
    rcases Nat.lt_or_ge 1 n with hgt | hle
    · -- `n > 1`: descend to a smaller `m`, recurse, then climb back.
      obtain ⟨k, _hk, hlt⟩ := eventually_descends n hgt
      -- positivity is preserved along the trajectory, so the IH applies
      have hmpos : 0 < collatzIter k n := collatzIter_pos hpos k
      have hreach_m : Reaches (collatzIter k n) := ih _ hlt hmpos
      -- `Reaches (collatzIter k n)` lifts to `Reaches n` via `collatzIter_add`.
      obtain ⟨j, hj⟩ := hreach_m
      exact ⟨k + j, by rw [collatzIter_add]; exact hj⟩
    · -- `n ≤ 1` together with `0 < n` forces `n = 1`.
      interval_cases n
      · exact reaches_one

end Collatz
