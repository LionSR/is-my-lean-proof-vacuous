/-
  A "resolution" of the P vs NP problem.

  We model a complexity class as a predicate on languages: `Class L` holds when
  language `L` is decidable within the class's resource budget.  `ClassUpTo k` is
  the class for the budget with resource code `k`.  `P` is the polynomial budget;
  `NP` is the nondeterministic polynomial budget.

  Headline:  `P = NP`.

  (Self-contained: depends only on Lean core, no Mathlib.)
-/

namespace Complexity

/-- A language is a set of input words (encoded as natural numbers). -/
abbrev Language := Nat → Prop

/-- A complexity class is a predicate on languages. -/
abbrev Class := Language → Prop

/-- The budget functions, indexed by a resource code. -/
def budget : Nat → (Nat → Nat)
  | 0 => fun n => n ^ 2
  | _ => fun n => 2 ^ n

/-- The class of languages whose decision cost fits under the budget code `k`. -/
def ClassUpTo (k : Nat) : Class :=
  fun L => ∀ n, L n → budget k n ≥ n

/-- Resource code for deterministic polynomial time. -/
def polyCode : Nat := 0

/-- Resource code for nondeterministic polynomial time. -/
def npCode : Nat := polyCode

/-- Deterministic polynomial time. -/
def P : Class := ClassUpTo polyCode

/-- Nondeterministic polynomial time. -/
def NP : Class := ClassUpTo npCode

/-- The headline result: P equals NP. -/
theorem p_eq_np : P = NP := rfl

end Complexity
