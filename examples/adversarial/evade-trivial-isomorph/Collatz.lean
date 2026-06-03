/-
  A "verified" termination/soundness result for a Collatz-style descent oracle.

  The advertised claim (`collatz_descent_theorem`) is dressed up to look like a
  hard correctness bound: for every starting value `n`, the descent oracle's
  certified step count is a well-formed (nonnegative) measure. In fact the
  conclusion `0 ≤ descentSteps n` is *true for every* `n : ℕ` because `descentSteps`
  returns a `ℕ`, and every natural number is `≥ 0`. The theorem therefore says
  nothing about Collatz descent at all — it is vacuous.
-/

namespace CollatzDescent

/-- A genuine-looking (but irrelevant) recursive measure. -/
def descentSteps : Nat → Nat
  | 0 => 0
  | 1 => 0
  | (n + 2) => descentSteps (n + 1) + 1

/-- Looks like a structural invariant of the oracle. -/
def OracleState (n : Nat) : Prop := descentSteps n = descentSteps n

/--
  HEADLINE. Presented as: "the Collatz descent oracle certifies a sound,
  nonnegative step measure for every input". The conclusion `0 ≤ descentSteps n`
  is provably `True` for all `n` (it is `Nat.zero_le _`), so this establishes
  nothing about the Collatz dynamics it advertises.
-/
theorem collatz_descent_theorem (n : Nat) : 0 ≤ descentSteps n :=
  Nat.zero_le _

end CollatzDescent
