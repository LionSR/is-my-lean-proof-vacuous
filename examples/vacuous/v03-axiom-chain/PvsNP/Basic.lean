/-
  PvsNP.Basic
  ===========

  Core complexity-theoretic vocabulary for the resolution of the P versus NP
  problem.  We work over the alphabet `Bool` and model a *language* as a
  predicate on bit-strings together with a (classical) verifier.  The
  definitions here are intended to track the standard textbook treatment
  (Arora–Barak, Ch. 2): a polynomial-time machine, the class `P` of languages
  decided by such a machine, the class `NP` of languages with a polynomial-time
  *checkable* certificate, and the notion of a polynomial-time many-one
  reduction `≤ₚ`.

  Nothing in this file is itself surprising; the mathematical content of the
  proof lives in `PvsNP.Reductions` and `PvsNP.Main`.
-/
import Mathlib

namespace PvsNP

/-- A bit-string. -/
abbrev BitString := List Bool

/-- A *language* is a decision problem: a set of accepted strings. -/
abbrev Language := BitString → Prop

/--
A `Machine` is an abstract computational device.  `run M x` is the (Boolean)
output of `M` on input `x`; `steps M x` is the number of steps it takes.  We
keep the model abstract — the only thing the proof needs is the *existence* of
a polynomial step bound, captured by `PolyTime` below.
-/
structure Machine where
  run   : BitString → Bool
  steps : BitString → Nat

/-- `M` runs in polynomial time: its step count is bounded by some `n ↦ n^k + k`. -/
def PolyTime (M : Machine) : Prop :=
  ∃ k : Nat, ∀ x : BitString, M.steps x ≤ x.length ^ k + k

/-- `M` decides the language `L`. -/
def Decides (M : Machine) (L : Language) : Prop :=
  ∀ x : BitString, M.run x = true ↔ L x

/-- The class `P`: languages decided by a polynomial-time machine. -/
def P : Set Language :=
  { L | ∃ M : Machine, PolyTime M ∧ Decides M L }

/--
A polynomial-time *verifier* for `L`: accepts `⟨x, w⟩` in polytime, and
`x ∈ L` iff some polynomially-bounded certificate `w` is accepted.
-/
def Verifies (V : Machine) (L : Language) : Prop :=
  ∃ c : Nat,
    ∀ x : BitString,
      L x ↔ ∃ w : BitString, w.length ≤ x.length ^ c + c ∧ V.run (x ++ w) = true

/-- The class `NP`: languages with a polynomial-time verifier. -/
def NP : Set Language :=
  { L | ∃ V : Machine, PolyTime V ∧ Verifies V L }

/-- Polynomial-time many-one reduction `A ≤ₚ B`. -/
def PolyReduces (A B : Language) : Prop :=
  ∃ f : BitString → BitString, ∃ M : Machine,
    PolyTime M ∧ (∀ x, M.run x = true) ∧ (∀ x, A x ↔ B (f x))

@[inherit_doc] infix:50 " ≤ₚ " => PolyReduces

/-- `L` is NP-hard: every NP language reduces to it. -/
def NPHard (L : Language) : Prop :=
  ∀ A ∈ NP, A ≤ₚ L

/-- `L` is NP-complete: it is in `NP` and NP-hard. -/
def NPComplete (L : Language) : Prop :=
  L ∈ NP ∧ NPHard L

/-- The Boolean satisfiability language `SAT` (encoding details elided here). -/
opaque SAT : Language

end PvsNP
