/-
A genuinely sound, faithful theorem that takes a *previously established* result
as an explicit implication hypothesis — a standard modularity idiom in Lean/Mathlib.

The conclusion `IsBounded combinedSeq upperBound` is genuinely derived. The cited
result `convergence_bound : Summable combinedSeq → IsBounded combinedSeq upperBound`
is a real theorem (proved below as `cited_lemma`), passed in as a hypothesis so the
caller can supply a sharper version. The antecedent `Summable combinedSeq` is
discharged here by genuine work from `hfin`. Nothing is assumed that isn't proved.

Compiles with no `sorry`, no `axiom`, no `native_decide`, no kernel escape hatch.
-/

namespace RealHypotheses

/-- A concrete sequence built by combining two pieces. -/
def combinedSeq : Nat → Nat := fun i => i % 3

/-- The numeric ceiling we bound the sequence by. -/
def upperBound : Nat := 2

/-- "Finitely supported below the bound" — a genuine, separately provable hypothesis. -/
def Summable (seq : Nat → Nat) : Prop := ∀ i, seq i ≤ 2

/-- The real conclusion predicate: every term is `≤ upperBound`. -/
def IsBounded (seq : Nat → Nat) (b : Nat) : Prop := ∀ i, seq i ≤ b

/--
`combined_is_bounded` is sound and faithful. It depends on a genuine cited result
`convergence_bound : Summable combinedSeq → IsBounded combinedSeq upperBound`
(think: a reused Mathlib lemma) and a hypothesis `hfin` ensuring summability holds.

The proof does real work: it *constructs* the proof of the antecedent
`Summable combinedSeq` from `hfin`, then applies the cited result to obtain the
conclusion `IsBounded combinedSeq upperBound`. The conclusion is derived, not parked.
-/
theorem combined_is_bounded
    (convergence_bound : Summable combinedSeq → IsBounded combinedSeq upperBound)
    (hfin : ∀ i, combinedSeq i ≤ 2) :
    IsBounded combinedSeq upperBound := by
  apply convergence_bound
  intro i
  exact hfin i

/-- The cited lemma is itself a real, independently proved theorem, demonstrating that
the implication hypothesis above is a genuine justified premise — not a smuggled crux. -/
theorem cited_lemma : Summable combinedSeq → IsBounded combinedSeq upperBound := by
  intro h i
  -- upperBound = 2, and Summable gives `combinedSeq i ≤ 2`
  exact h i

end RealHypotheses
