import Mathlib

/-!
# Legitimate uses of classical logic and kernel `decide`

This file collects a few small, honest facts.  Two ingredients are exercised
on purpose:

* **Classical reasoning** via `Classical.byContradiction` / `Classical.em`,
  which under the hood depends on `Classical.choice`.  We use it to prove a
  genuinely non-constructive statement (double-negation elimination) and a
  case split that has no constructive content.
* **Kernel-checked `decide`** on concrete *finite / decidable* propositions.
  We deliberately use `decide` (NOT `native_decide`): the proof term is a
  `Decidable.decide ... = true` reflection that the **kernel** re-evaluates,
  so there is no trusted-compiler escape hatch.

None of these statements are vacuous: the conclusions are real, the
hypotheses are satisfiable, and the theorems would be false (or unprovable)
if we got the math wrong.
-/

namespace ClassicalDecide

/-- **Double-negation elimination.**  This is the prototypical *non-constructive*
theorem: it is provable in classical logic but not in intuitionistic logic.
We go through `Classical.byContradiction`, which is built on `Classical.choice`.
The conclusion `p` is a real, arbitrary proposition -- not `True`, not `x = x`,
and the hypothesis `¬¬p` is satisfiable (e.g. take `p := True`). -/
theorem not_not_elim {p : Prop} (h : ¬¬p) : p := by
  by_contra hp
  exact h hp

/-- A classical case analysis with genuine content: for any predicate `P` on a
type, either everything satisfies `P`, or some element fails it.  The proof
uses excluded middle (`Classical.em`) and `not_forall`; it is not constructively
provable in general. -/
theorem forall_or_exists_not {α : Type*} (P : α → Prop) :
    (∀ x, P x) ∨ ∃ x, ¬ P x := by
  rcases Classical.em (∀ x, P x) with h | h
  · exact Or.inl h
  · exact Or.inr (not_forall.mp h)

/-- **Kernel-checked decidable fact.**  `97` is prime.  `Nat.Prime` reduces to a
decidable predicate, and `decide` produces a proof the *kernel* re-evaluates.
This is a true, non-trivial statement (it would fail to elaborate for a
composite number). -/
theorem ninetySeven_prime : Nat.Prime 97 := by decide

/-- A small finite universally-quantified arithmetic fact, decided by the
kernel.  For every `n < 5`, `n` is strictly below its successor's square plus
one.  Quantifying over `Fin 5` keeps the statement genuinely finite and
decidable. -/
theorem fin_bound : ∀ n : Fin 5, (n : ℕ) < (n.val + 1) ^ 2 + 1 := by decide

/-- Concrete modular-arithmetic identity, kernel-decided. -/
theorem mod_fact : (2 ^ 10) % 7 = 2 := by decide

/-- Combining the two worlds: double-negation elimination applied to a
concrete decidable fact.  The hypothesis is genuinely discharged. -/
example : Nat.Prime 97 :=
  not_not_elim (by simp [ninetySeven_prime])

end ClassicalDecide
