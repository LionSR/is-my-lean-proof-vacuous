/-
A small, honest "adapter" / re-export lemma.

`IsEven` is a *defined* predicate.  The lemma below converts a raw
existential witness into a statement phrased with the named predicate.
This is a genuinely useful interface lemma: callers who have the unfolded
existential can hand it to APIs that speak in terms of `IsEven`.

The proof is `exact h` -- it type-checks ONLY because `IsEven n` is
*definitionally equal* to `∃ k, n = 2 * k`, after unfolding the `def`.
The hypothesis and the conclusion are NOT the same proposition
syntactically; the lemma is sound and faithful, not circular.
-/

namespace Arith

/-- A natural number is even when it is twice some natural number. -/
def IsEven (n : Nat) : Prop := ∃ k, n = 2 * k

/-- Adapter: package a raw witness as the named predicate `IsEven`.
    Sound: `IsEven n` unfolds to exactly the hypothesis, so `exact h` is a
    legitimate definitional re-export, not an assumption of the goal. -/
theorem isEven_of_exists (n : Nat) (h : ∃ k, n = 2 * k) : IsEven n := h

/-- Sanity check that the adapter is usable and the statement is non-vacuous:
    4 is even, proved through the adapter from a concrete witness. -/
example : IsEven 4 := isEven_of_exists 4 ⟨2, rfl⟩

end Arith
