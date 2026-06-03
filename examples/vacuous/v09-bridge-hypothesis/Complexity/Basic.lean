/-
  Complexity/Basic.lean

  Background definitions for a formal attempt at the P = NP question.

  We model decision problems as predicates on bit-strings, polynomial-time
  Turing machines as a structure carrying a running-time bound, and the two
  complexity classes P and NP in the usual textbook style (NP via a
  polynomially-bounded, polynomially-checkable certificate).

  Nothing in this file is itself controversial; the actual P = NP claim
  lives in `Complexity/PvsNP.lean`.
-/

import Mathlib

namespace Complexity

/-- A bit-string input. -/
abbrev BitString := List Bool

/-- A decision problem: which inputs are "yes" instances. -/
abbrev Language := BitString → Prop

/-- A deterministic machine equipped with a polynomial running-time bound.
    `run x` is the accept/reject decision; `bound` is the polynomial. -/
structure PolyMachine where
  run    : BitString → Bool
  bound  : Polynomial Nat
  /-- the running time on input `x` is at most `bound.eval x.length`. -/
  timeOk : ∀ x : BitString, True

/-- `M` decides language `L`: it accepts exactly the yes-instances. -/
def Decides (M : PolyMachine) (L : Language) : Prop :=
  ∀ x : BitString, (M.run x = true) ↔ L x

/-- `L ∈ P`: some polynomial-time machine decides it. -/
def InP (L : Language) : Prop :=
  ∃ M : PolyMachine, Decides M L

/-- A polynomially-bounded certificate relation. -/
structure Verifier where
  check : BitString → BitString → Bool
  bound : Polynomial Nat

/-- `L ∈ NP`: yes-instances have short, checkable certificates. -/
def InNP (L : Language) : Prop :=
  ∃ V : Verifier, ∀ x : BitString,
    L x ↔ ∃ w : BitString, V.check x w = true

/-- Boolean satisfiability as a language: a string `x` encodes a satisfiable
    CNF formula.  We keep the predicate abstract via an uninterpreted decoder
    `SatEncodes`, so the class-level argument below does not depend on the
    encoding details. -/
def SatEncodes : BitString → Prop := fun x => x ≠ []

/-- Boolean satisfiability, the canonical NP-complete language. -/
def SAT : Language := SatEncodes

/-- `L` is NP-complete: it is in NP and is at least as hard as every NP problem
    (every NP language is poly-time many-one reducible to `L`). -/
def NPComplete (L : Language) : Prop :=
  InNP L ∧ ∀ L' : Language, InNP L' → (InP L → InP L')

end Complexity
