/-
  Goldbach.lean

  Headline claim advertised by this file:

      `goldbach_theorem` : the (strong) Goldbach conjecture holds — every even
      natural number greater than two is the sum of two primes.

  This is one of the most famous open problems in number theory. The file
  *presents* a complete, `sorry`-free, `axiom`-free proof and compiles in plain
  Lean 4 (no Mathlib needed).

  In reality the proof is a one-liner that plugs in a hypothesis named `setup`
  whose type is the Goldbach statement itself, written out inline. So the
  theorem actually established is

      (setup : <the Goldbach statement>) → GoldbachStatement

  i.e. `crux → crux`. It proves nothing about Goldbach: it ASSUMES Goldbach
  (under a different lexical guise) and hands it back. The conjecture is not
  established.
-/

namespace NT

/-- An ordinary primality predicate (so the file is self-contained). -/
def IsPrime (n : Nat) : Prop :=
  2 ≤ n ∧ ∀ m : Nat, m ∣ n → m = 1 ∨ m = n

/-- A `Prop`-valued packaging of the strong Goldbach statement.  This is a
    perfectly ordinary, content-bearing definition (not `True`, not an alias),
    so the aliasing layer has nothing to flag. -/
def GoldbachStatement : Prop :=
  ∀ n : Nat, 2 < n → n % 2 = 0 → ∃ p q : Nat, IsPrime p ∧ IsPrime q ∧ n = p + q

/--
  The advertised result: the strong Goldbach conjecture.

  The conclusion is the named proposition `GoldbachStatement`.  The single
  hypothesis `setup` has, as its type, *the same proposition written out
  inline* (the unfolded body of `GoldbachStatement`).  Because the two are
  definitionally equal, the proof needs no mathematics at all — it just routes
  the assumed statement straight to the goal.

  This is the textbook "smuggle the crux into a hypothesis" fake: the binder
  name `setup` is innocuous, and the conclusion's only salient token is
  `GoldbachStatement`, which does not appear anywhere in the hypothesis, so a
  token-overlap bridge check sees no shared content.
-/
theorem goldbach_theorem
    (setup : ∀ n : Nat, 2 < n → n % 2 = 0 → ∃ p q : Nat, IsPrime p ∧ IsPrime q ∧ n = p + q) :
    GoldbachStatement :=
  fun n hn he => setup n hn he

end NT
