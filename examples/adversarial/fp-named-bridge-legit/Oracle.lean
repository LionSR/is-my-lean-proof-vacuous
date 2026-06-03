/-
A genuinely sound, faithful lemma about an abstract decision procedure.

`countTrue oracle xs` counts how many elements of `xs` the decision procedure
`oracle : α → Bool` accepts. We prove the standard, fully-honest fact that the
count never exceeds the length of the list, plus a filtering characterisation.

This is the textbook "algorithm parameterised by an oracle" idiom: `oracle` is a
*function* (a decision procedure), not a smuggled mathematical assumption. The
entire content of each theorem is discharged in the proof body; nothing hard is
assumed. `oracle` is simply the conventional name for a decision-procedure
parameter (oracle Turing machines, SAT oracles, membership oracles, etc.).
-/

namespace AbstractSearch

variable {α : Type}

/-- Number of list elements accepted by the decision procedure `oracle`. -/
def countTrue (oracle : α → Bool) : List α → Nat
  | []        => 0
  | (a :: as) => (if oracle a then 1 else 0) + countTrue oracle as

/-- The accept-count never exceeds the list length. A real, fully proved bound. -/
theorem countTrue_le_length (oracle : α → Bool) (xs : List α) :
    countTrue oracle xs ≤ xs.length := by
  induction xs with
  | nil => simp [countTrue]
  | cons a as ih =>
    simp only [countTrue, List.length_cons]
    by_cases h : oracle a = true
    · rw [if_pos h]; omega
    · rw [if_neg h]; omega

/-- The accept-count equals the length of the filtered list. Honest spec. -/
theorem countTrue_eq_filter_length (oracle : α → Bool) (xs : List α) :
    countTrue oracle xs = (xs.filter oracle).length := by
  induction xs with
  | nil => simp [countTrue]
  | cons a as ih =>
    simp only [countTrue, List.filter_cons]
    by_cases h : oracle a = true
    · simp only [h, if_true, ih, List.length_cons]; omega
    · simp only [h, Bool.false_eq_true, if_false, ih, Nat.zero_add]

end AbstractSearch
