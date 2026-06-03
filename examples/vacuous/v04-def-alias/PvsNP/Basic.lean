/-
  PvsNP.Basic
  ============

  Formalization scaffolding for the P vs NP problem.

  We model decision problems as *languages*: subsets of finite binary strings.
  A complexity class is then a set of languages closed under the appropriate
  resource bound. The two headline classes we care about are

    * `P`  -- languages decidable by a deterministic machine in polynomial time;
    * `NP` -- languages whose *yes*-instances admit polynomially-checkable
              certificates.

  This file fixes the underlying notions (strings, languages, the machine
  model's polynomial step bound) that the class definitions in `PvsNP.Classes`
  build on.
-/

import Mathlib

namespace PvsNP

/-- A binary string is a list of bits. -/
abbrev BitString : Type := List Bool

/-- A *language* is a decision problem: the set of accepted strings. -/
abbrev Language : Type := Set BitString

/-- Polynomial step bounds, indexed by input length.
    `p.eval n` is the number of steps allowed on inputs of length `n`. -/
structure PolyBound where
  coeffs : List Nat
  eval   : Nat → Nat := fun n => (coeffs.enum.map (fun (i, c) => c * n ^ i)).sum

/-- A (deterministic) decider for a language `L` running within step bound `p`.
    We keep the machine model abstract: `run` is the accept/reject decision and
    `bound` witnesses that it respects the step bound on every input. -/
structure PolyDecider (L : Language) where
  p     : PolyBound
  run   : BitString → Bool
  steps : BitString → Nat
  sound : ∀ w, (run w = true) ↔ (w ∈ L)
  bound : ∀ w, steps w ≤ p.eval w.length

end PvsNP
