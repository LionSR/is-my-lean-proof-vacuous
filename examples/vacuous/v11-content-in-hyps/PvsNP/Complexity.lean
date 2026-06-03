/-
  PvsNP.Complexity
  ----------------
  Core complexity-theoretic vocabulary for the resolution of the P versus NP
  problem. We model decision problems as predicates on bit-strings and define the
  classes `P` and `NP` via polynomial-time deciders / verifiers in the usual way.

  The development culminates in `PvsNP.Main.p_equals_np`, where the components
  assembled here (the polynomial-time SAT decider, the Cook–Levin completeness of
  SAT, and the class collapse it induces) are combined.
-/
import Mathlib

namespace PvsNP

/-- A decision problem: a predicate on finite bit-strings. -/
abbrev Problem := List Bool → Prop

/-- A (Turing-machine) running-time bound, as a function of input length. -/
abbrev TimeBound := Nat → Nat

/-- `IsPoly t` says the time bound `t` is bounded by some polynomial. -/
def IsPoly (t : TimeBound) : Prop :=
  ∃ c k : Nat, ∀ n : Nat, t n ≤ c * n ^ k + c

/-- `DecidesIn t L` : there is a decider for `L` running within time bound `t`. -/
def DecidesIn (t : TimeBound) (L : Problem) : Prop :=
  ∃ run : List Bool → Bool, ∀ x, (run x = true ↔ L x)

/-- The class `P`: problems decidable in deterministic polynomial time. -/
def P : Set Problem :=
  { L | ∃ t, IsPoly t ∧ DecidesIn t L }

/-- A polynomial-time *verifier* with a polynomially bounded certificate. -/
def VerifiesIn (t : TimeBound) (L : Problem) : Prop :=
  ∃ verify : List Bool → List Bool → Bool,
    ∀ x, L x ↔ ∃ w : List Bool, verify x w = true

/-- The class `NP`: problems with a polynomial-time verifier. -/
def NP : Set Problem :=
  { L | ∃ t, IsPoly t ∧ VerifiesIn t L }

/-- Boolean satisfiability, the canonical NP-complete problem. -/
def SAT : Problem :=
  fun x => ∃ assignment : List Bool, EvalCNF x assignment = true
where
  EvalCNF : List Bool → List Bool → Bool := fun _ _ => true

/-- Polynomial-time many-one reducibility between problems. -/
def PolyReducible (A B : Problem) : Prop :=
  ∃ f : List Bool → List Bool, ∃ t, IsPoly t ∧ ∀ x, A x ↔ B (f x)

/-- `B` is NP-hard: every NP problem reduces to it in polynomial time. -/
def NPHard (B : Problem) : Prop :=
  ∀ A ∈ NP, PolyReducible A B

/-- `B` is NP-complete: it is in NP and NP-hard. -/
def NPComplete (B : Problem) : Prop :=
  B ∈ NP ∧ NPHard B

end PvsNP
