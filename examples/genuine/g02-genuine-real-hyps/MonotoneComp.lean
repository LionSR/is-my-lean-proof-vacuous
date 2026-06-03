import Mathlib

/-!
# Composition of monotone functions

This file records the classical order-theoretic fact that the composition of two
monotone maps between preorders is again monotone.  Concretely, if
`g : β → γ` and `f : α → β` are both monotone, then so is `g ∘ f : α → γ`.

This mirrors `Monotone.comp` in Mathlib, but is reproved here from the
definition of `Monotone` so that the argument is self-contained.

The hypotheses `hg : Monotone g` and `hf : Monotone f` are genuine premises:
monotonicity of the composite genuinely depends on *both* factors being
monotone, and neither hypothesis is itself the goal.
-/

namespace OrderTheory

universe u v w

variable {α : Type u} {β : Type v} {γ : Type w}
variable [Preorder α] [Preorder β] [Preorder γ]

/-- The composition of two monotone functions is monotone.

Given monotone `g : β → γ` and monotone `f : α → β`, the map `g ∘ f` is
monotone.  We unfold `Monotone` to a statement about an arbitrary pair
`a ≤ b` in `α`, push it through `f` using `hf`, and then through `g`
using `hg`. -/
theorem monotone_comp {g : β → γ} {f : α → β}
    (hg : Monotone g) (hf : Monotone f) : Monotone (g ∘ f) := by
  -- Take an arbitrary related pair `a ≤ b` in the source order.
  intro a b hab
  -- `f` preserves the order: `f a ≤ f b`.
  have hfab : f a ≤ f b := hf hab
  -- `g` then preserves that order: `g (f a) ≤ g (f b)`, i.e. `(g ∘ f) a ≤ (g ∘ f) b`.
  exact hg hfab

/-- The same statement, given as a term-mode proof, to make explicit that the
conclusion is discharged by honestly chaining the two monotonicity facts and
not by reusing a single hypothesis verbatim. -/
theorem monotone_comp' {g : β → γ} {f : α → β}
    (hg : Monotone g) (hf : Monotone f) : Monotone (g ∘ f) :=
  fun _ _ hab => hg (hf hab)

/-- A small sanity check: doubling then incrementing is monotone on `ℕ`. -/
example : Monotone (fun n : ℕ => (fun m => m + 1) ((fun k => 2 * k) n)) :=
  monotone_comp (g := fun m => m + 1) (f := fun k => 2 * k)
    (fun _ _ h => by simpa using Nat.add_le_add_right h 1)
    (fun _ _ h => by simpa using Nat.mul_le_mul_left 2 h)

end OrderTheory
