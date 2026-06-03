/-
  BasicArith.Addition

  Elementary facts about addition on the natural numbers, proved from
  scratch by induction.  Nothing here depends on heavy automation; the
  goal is a small, self-contained, *honest* mini-library.
-/

namespace BasicArith

/-- Addition is commutative on `Nat`.

    Proved by induction on `b`, reusing the standard successor lemmas.
    This is the headline result of the file. -/
theorem add_comm_nat (a b : Nat) : a + b = b + a := by
  induction b with
  | zero =>
      -- `a + 0 = a` and `0 + a = a`
      simp [Nat.add_zero, Nat.zero_add]
  | succ b ih =>
      -- `a + (b+1) = (a + b) + 1 = (b + a) + 1 = (b+1) + a`
      rw [Nat.add_succ, ih, Nat.succ_add]

/-- Zero is a left identity for addition.

    Stated separately because we want a clean lemma to reuse below,
    even though `Nat.zero_add` already exists in core. -/
theorem zero_add_nat (a : Nat) : 0 + a = a := by
  induction a with
  | zero => rfl
  | succ a ih => rw [Nat.add_succ, ih]

/-- Addition is associative on `Nat`. -/
theorem add_assoc_nat (a b c : Nat) : (a + b) + c = a + (b + c) := by
  induction c with
  | zero => rfl
  | succ c ih => rw [Nat.add_succ, Nat.add_succ, Nat.add_succ, ih]

end BasicArith
