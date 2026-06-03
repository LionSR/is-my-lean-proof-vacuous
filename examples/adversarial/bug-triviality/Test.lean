-- Headline: a genuine, fully-proved nontrivial theorem (no sorry, no axiom).
theorem main_theorem (n : Nat) : Nat.gcd n n = n := by
  simp [Nat.gcd_self]

-- A harmless, legitimate definitional helper elsewhere in the same large repo.
-- Its conclusion `Nat.gcd a a = Nat.gcd a a` is a reflexive restatement; it
-- shares the token `Nat.gcd` with the headline's conclusion.
theorem gcd_rfl_aux (a : Nat) : Nat.gcd a a = Nat.gcd a a := rfl
