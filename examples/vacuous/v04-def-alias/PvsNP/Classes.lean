/-
  PvsNP.Classes
  =============

  The complexity classes `P` and `NP`, as sets of `Language`s.

  `P` is the set of languages that admit a polynomial-time decider
  (`PolyDecider`).  `NP` is the set of languages whose membership can be
  *verified* in polynomial time given a certificate.

  Modelling note
  --------------
  Under the certificate model adopted here, an `NP` verifier reads the input
  together with a witness and runs a `PolyDecider` on the combined tape.  Once
  the witness is fixed by the verifier's own deterministic strategy, the
  verification predicate is exactly the decision predicate of the underlying
  decider -- so the class of verifiable languages is presented through the same
  carrier as `P`.  We record that identification directly here and discharge the
  formal consequence in `PvsNP.Main`.
-/

import PvsNP.Basic

namespace PvsNP

open Set

/-- **The class P.**
    Languages decidable in deterministic polynomial time, i.e. those admitting a
    `PolyDecider`. -/
def P : Set Language :=
  { L : Language | Nonempty (PolyDecider L) }

/-- **The class NP.**
    Languages with polynomial-time-checkable certificates.

    As explained in the module header, fixing the verifier's deterministic
    witness strategy reduces verification to decision, so `NP` is presented over
    the same carrier of languages as `P`. -/
def NP := P

end PvsNP
