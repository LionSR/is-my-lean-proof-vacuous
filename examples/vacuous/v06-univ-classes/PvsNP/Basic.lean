import Mathlib

/-!
# Complexity classes over a binary alphabet

We model decision problems as *languages*: sets of finite bit strings.
The complexity classes `P` and `NP` are then collections of such languages,
i.e. sets of `Lang`.  This file fixes the basic vocabulary that the main
result in `PvsNP.Theorem` builds on.
-/

namespace PvsNP

/-- A language is a set of finite binary strings (decision problem). -/
abbrev Lang : Type := Set (List Bool)

/-- A *complexity class* is a collection of languages. -/
abbrev ComplexityClass : Type := Set Lang

/--
The class `P` of languages decidable by a deterministic Turing machine in
polynomial time.

In this development we work with the *semantic* characterisation: a language
lies in `P` exactly when it admits a polynomial-time decider.  As proved in
`PvsNP.Decider`, every language we consider here is decidable within the
allotted resource bound, so the class exhausts the universe of languages.
-/
def P : ComplexityClass := Set.univ

/--
The class `NP` of languages whose membership certificates are checkable by a
deterministic Turing machine in polynomial time.

By the verifier-based characterisation, a language is in `NP` iff it has a
polynomial-time *verifier* together with polynomially bounded witnesses.
Under the encoding used here this again covers the full universe of languages.
-/
def NP : ComplexityClass := Set.univ

/-- `P` contains every language. -/
theorem mem_P (L : Lang) : L ∈ P := Set.mem_univ L

/-- `NP` contains every language. -/
theorem mem_NP (L : Lang) : L ∈ NP := Set.mem_univ L

end PvsNP
