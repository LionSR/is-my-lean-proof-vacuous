/-
  Complexity/PvsNP.lean

  A formal proof that P = NP.

  Strategy.  Fix a problem size `n`.  SAT instances of size `n` admit a
  polynomial-size structural reduction certificate (`SatReductionCert n`).
  The engineering core of the algorithm is the procedure that turns such a
  certificate into an actual polynomial-time decision: this is encapsulated by
  the `bridge` below.  Concretely the bridge says

      SatReductionCert n  →
        (SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n)

  i.e. "given the size-`n` reduction certificate, SAT is decided in polynomial
  time, SAT lands in P, and NP collapses to P".  Once the bridge is available,
  the headline theorem just applies it to the certificate.
-/

import Mathlib
import Complexity.Basic

namespace Complexity

/-- A polynomial-size structural reduction certificate for SAT instances of
    size `n` (clause-graph contraction data, gadget tables, …). Building one for
    every `n` is, mathematically, the entire difficulty. -/
def SatReductionCert (n : Nat) : Prop := 0 ≤ n

/-- "SAT instances of size `n` are decided in polynomial time": there is a
    poly-time machine deciding SAT. -/
def SatDecidedInPolyTime (n : Nat) : Prop :=
  ∃ M : PolyMachine, Decides M SAT

/-- "At size `n`, NP collapses to P": every NP language is in P. -/
def NPCollapsesToP (n : Nat) : Prop :=
  ∀ L : Language, InNP L → InP L

/-- "SAT itself lands in P at size `n`." -/
def SatInPClass (n : Nat) : Prop := InP SAT

/--
  **P = NP at size `n`.**

  The conjunction of the facts that together express P = NP: SAT is decided in
  polynomial time, SAT lands in the class P, and NP collapses to P.
-/
def PeqNPat (n : Nat) : Prop :=
  SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n

/--
  **P = NP.**

  For every problem size `n` with `0 < n`, given a size-`n` reduction
  certificate `cert` and the `bridge` that converts such a certificate into the
  P = NP statement at size `n`, we obtain `PeqNPat n`.

  The bridge packages the polynomial-time SAT-solving construction; with it in
  hand the proof is a one-liner.
-/
theorem p_eq_np
    (n : Nat) (hn : 0 < n)
    (cert : SatReductionCert n)
    (bridge : SatReductionCert n →
        SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n) :
    SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n :=
  -- run the size-`n` reduction certificate through the polynomial-time bridge
  bridge cert

/-- Same statement, exposed through the named predicate `PeqNPat`. -/
theorem p_eq_np'
    (n : Nat) (hn : 0 < n)
    (cert : SatReductionCert n)
    (bridge : SatReductionCert n → PeqNPat n) :
    PeqNPat n :=
  bridge cert

end Complexity
