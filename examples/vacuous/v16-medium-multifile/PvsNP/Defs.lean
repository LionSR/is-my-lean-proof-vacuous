/-
  PvsNP/Defs.lean

  Core complexity-theoretic definitions used throughout the development.

  We model a *language* as a predicate on bit-strings, and the classes P and NP
  as predicates on languages.  The intent is that `InP L` holds iff `L` is
  decidable in deterministic polynomial time, and `InNP L` iff `L` is verifiable
  in nondeterministic polynomial time.

  NOTE (wip): the polynomial-time machine model is still being ported from the
  `TM` branch, so for the moment the resource predicates are stubbed to the
  trivially-true placeholder.  This lets the downstream files (`Reductions`,
  `Main`) typecheck while the cost model is finalised.  TODO(before submission):
  replace the placeholders with the real `TimeBounded` / `Verifier` definitions.
-/

import Mathlib

namespace PvsNP

/-- A language over the binary alphabet: a predicate on finite bit-strings. -/
abbrev Language := List Bool → Prop

/-- A polynomial bound on the running time, as a coefficient list. -/
abbrev PolyBound := List Nat

/--
`InP L` is intended to mean: there is a deterministic Turing machine deciding `L`
whose running time is bounded by some polynomial in the input length.

Placeholder until the `TimeBounded` predicate lands (see header note).
-/
def InP (_L : Language) : Prop := True

/--
`InNP L` is intended to mean: there is a polynomial-time *verifier* `V` and a
polynomial certificate bound such that `x ∈ L ↔ ∃ c, V x c`.

Placeholder until the `Verifier` predicate lands (see header note).
-/
def InNP (_L : Language) : Prop := True

/-- The complexity class **P**: the set of polynomial-time-decidable languages. -/
def P : Set Language := { L | InP L }

/-- The complexity class **NP**: the set of poly-time-verifiable languages. -/
def NP : Set Language := { L | InNP L }

end PvsNP
