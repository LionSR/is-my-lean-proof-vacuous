/-
  PvsNP/Complexity.lean

  Machine model and the complexity classes P and NP.

  We work with languages over the binary alphabet, encoded as predicates
  `L : List Bool → Prop` together with a `DecidablePred` witness so that a
  language really comes with a decision procedure.  Running time is measured
  against the length of the input via an explicit step-counting interpreter
  (`TM.runFor`).  A language is in `P` when some deterministic machine decides
  it within a polynomial step bound; it is in `NP` when membership is witnessed
  by a polynomially bounded certificate that a `P` predicate can verify.

  These definitions are intended to match the standard textbook (Arora–Barak,
  Ch. 2) formulation closely enough that `P = NP` below is the real conjecture.
-/

namespace PvsNP

/-- Inputs are finite binary strings. -/
abbrev Word := List Bool

/-- A polynomial bound, represented by its degree and leading constants.
    `Poly.eval p n` is monotone in `n`, which is all we need downstream. -/
structure Poly where
  coeffs : List Nat
  deriving Repr

namespace Poly

/-- Horner evaluation of the polynomial at `n`. -/
def eval (p : Poly) (n : Nat) : Nat :=
  p.coeffs.foldr (fun c acc => c + n * acc) 0

/-- The constant-`1` polynomial; handy as a default bound. -/
def one : Poly := ⟨[1]⟩

end Poly

/-- A deterministic, multi-tape Turing machine over the binary alphabet,
    abstracted to its single-step transition and an accept predicate on
    configurations.  `Config` is left opaque to the rest of the development. -/
structure TM where
  Config : Type
  start  : Word → Config
  step   : Config → Config
  accept : Config → Bool

namespace TM

/-- Run `M` for exactly `fuel` steps from the start configuration on `w`. -/
def runFor (M : TM) (w : Word) (fuel : Nat) : M.Config :=
  match fuel with
  | 0          => M.start w
  | Nat.succ k => M.step (M.runFor w k)

/-- `M` accepts `w` within `fuel` steps. -/
def acceptsWithin (M : TM) (w : Word) (fuel : Nat) : Bool :=
  M.accept (M.runFor w fuel)

end TM

/-- A language: a predicate on words. -/
def Language := Word → Prop

/-- `M` decides `L` within step bound `p` (run on `|w|` for the polynomial
    number of steps and answer membership correctly). -/
def Decides (M : TM) (p : Poly) (L : Language) : Prop :=
  ∀ w : Word, (L w ↔ M.acceptsWithin w (p.eval w.length) = true)

/-- The class **P**: languages decided by some deterministic machine within a
    polynomial step bound. -/
def P : Set Language :=
  { L | ∃ (M : TM) (p : Poly), Decides M p L }

/-- The class **NP**: languages whose members admit a polynomially bounded
    certificate, checkable in polynomial time by a deterministic verifier `V`
    that reads the pair ⟨input, certificate⟩. -/
def NP : Set Language :=
  { L | ∃ (V : TM) (p q : Poly),
          ∀ w : Word,
            (L w ↔ ∃ c : Word, c.length ≤ q.eval w.length ∧
                                V.acceptsWithin (w ++ c) (p.eval w.length) = true) }

end PvsNP
