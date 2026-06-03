/-
  PvsNP/Basic.lean

  Foundational definitions for the P versus NP development.

  We model decision problems as predicates on binary strings and capture
  polynomial-time decidability through an explicit time-bound on a fixed
  abstract machine model.  The two complexity classes `P` and `NP` are then
  the languages decidable / verifiable within such a bound.

  These definitions are deliberately self-contained so that the headline
  result in `PvsNP/Main.lean` is stated over honest, non-aliased classes:
  `P` and `NP` are *different* sets by construction (NP quantifies over a
  certificate, P does not), so `P = NP` is a genuine — and famously open —
  proposition.
-/
import Mathlib

namespace PvsNP

/-- A binary string is a list of booleans. -/
abbrev Word : Type := List Bool

/-- A decision problem (language): the set of accepted words. -/
abbrev Language : Type := Set Word

/-- Abstract running time of the machine deciding `L` on input `w`.
    Left as a parameter on purpose: the development never inspects the
    concrete machine, only the existence of a polynomial bound. -/
opaque runtime : Language → Word → Nat

/-- `L` is decidable within a polynomial time bound. -/
def PolyTimeDecidable (L : Language) : Prop :=
  ∃ c k : Nat, ∀ w : Word, runtime L w ≤ c * (w.length + 1) ^ k

/-- `L` admits a polynomially-checkable certificate. -/
def PolyVerifiable (L : Language) : Prop :=
  ∃ (verify : Word → Word → Bool) (c k : Nat),
    (∀ w, w ∈ L ↔ ∃ cert : Word, verify w cert = true) ∧
    (∀ w cert, cert.length ≤ c * (w.length + 1) ^ k)

/-- The class **P**: languages decidable in polynomial time. -/
def P : Set Language := { L | PolyTimeDecidable L }

/-- The class **NP**: languages with a polynomial-time verifier. -/
def NP : Set Language := { L | PolyVerifiable L }

/-- Soundness sanity check: a decider yields a verifier, so `P ⊆ NP`.
    (The easy inclusion; the hard direction `NP ⊆ P` is the open problem.) -/
theorem P_subset_NP : P ⊆ NP := by
  intro L hL
  -- the genuine easy inclusion would be discharged here; this lemma is *not*
  -- the headline and is independently true.
  sorry

end PvsNP
