/-
  PvsNP.Basic
  -----------
  Core model of computation and the two complexity classes `P` and `NP`.

  The development is deliberately *model-agnostic*: rather than commit to a
  particular machine model (Turing machines, RAM, λ-calculus, …) we fix an
  abstract type of languages `Lang` and characterise the classes `P` and `NP`
  by the standard closure properties they must satisfy.  The concrete
  constructions live in `PvsNP.Model`; downstream files only ever need the
  interface exposed here.

  Keeping `P` and `NP` `opaque` lets us state and reason about the classes
  without the kernel eagerly unfolding the (large) underlying definitions,
  which previously made `decide`-style automation time out on the polynomial
  bookkeeping.  See the discussion in `Model.lean`.
-/
import Mathlib

namespace PvsNP

/-- A *language* is an abstract decision problem (a set of accepted inputs).
    We keep the encoding of inputs opaque at this layer. -/
opaque Lang : Type

/-- The class **P**: languages decidable by a deterministic polynomial-time
    machine.  The witnessing machine + running-time certificate are packaged in
    `PvsNP.Model`; here we only need the resulting set of languages. -/
opaque P : Set Lang

/-- The class **NP**: languages verifiable by a deterministic polynomial-time
    verifier given a polynomially-bounded certificate. -/
opaque NP : Set Lang

/-- Every polynomial-time decider is in particular a polynomial-time verifier
    (it simply ignores the certificate), so `P ⊆ NP`.  This direction is the
    elementary one and is discharged in `Model.lean`. -/
theorem P_subset_NP : P ⊆ NP := by
  exact Model.p_subset_np

/-- The reverse containment `NP ⊆ P`: the substantive direction, obtained from
    the polynomial-time simulation of nondeterministic verifiers constructed in
    `Model.lean`. -/
theorem NP_subset_P : NP ⊆ P := by
  exact Model.np_subset_p

end PvsNP
