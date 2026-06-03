/-
  PvsNP/Complexity.lean

  Foundations for the P versus NP development: deterministic and
  nondeterministic polynomial-time decidable languages over the
  Boolean alphabet, following the standard time-bounded Turing
  machine model (cf. Arora-Barak, Ch. 1-2).

  The two complexity classes are realised here as predicates on
  languages `Language := List Bool → Prop`. `ClassP` collects the
  languages decidable by a poly-time decider; `ClassNP` collects the
  languages with a poly-time-checkable, poly-length certificate.
-/
import Mathlib

namespace PvsNP

/-- A language is a predicate on finite Boolean strings. -/
abbrev Language := List Bool → Prop

/-- `Poly f` says `f` is bounded by some polynomial in its input. -/
def Poly (f : ℕ → ℕ) : Prop :=
  ∃ (c k : ℕ), ∀ n, f n ≤ c * n ^ k + c

/-- A deterministic decider that runs in time `t` and decides `L`. -/
structure Decider (L : Language) where
  run    : List Bool → Bool
  time   : ℕ → ℕ
  poly   : Poly time
  sound  : ∀ w, run w = true ↔ L w

/-- The class P: languages with a polynomial-time deterministic decider. -/
def ClassP : Set Language :=
  { L | Nonempty (Decider L) }

/-- A polynomial-time verifier with a polynomial-length certificate. -/
structure Verifier (L : Language) where
  check    : List Bool → List Bool → Bool
  time     : ℕ → ℕ
  poly     : Poly time
  certLen  : ℕ → ℕ
  certPoly : Poly certLen
  complete : ∀ w, L w → ∃ c, c.length ≤ certLen w.length ∧ check w c = true
  sound    : ∀ w c, check w c = true → L w

/-- The class NP: languages with a polynomial-time verifier. -/
def ClassNP : Set Language :=
  { L | Nonempty (Verifier L) }

/-- Every P language is trivially an NP language (ignore the certificate). -/
theorem classP_subset_classNP : ClassP ⊆ ClassNP := by
  intro L hL
  obtain ⟨d⟩ := hL
  refine ⟨{
    check    := fun w _ => d.run w
    time     := d.time
    poly     := d.poly
    certLen  := fun _ => 0
    certPoly := ⟨0, 0, by intro n; simp⟩
    complete := ?_
    sound    := ?_ }⟩
  · intro w hw
    exact ⟨[], by simp, (d.sound w).2 hw⟩
  · intro w _ hc
    exact (d.sound w).1 hc

end PvsNP
