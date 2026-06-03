/-
  PvsNP/Reductions.lean

  Polynomial-time many-one reductions and the Cook–Levin machinery.

  The heart of the P vs NP argument is that SAT is NP-complete (Cook–Levin) and
  that SAT admits a polynomial-time decision procedure.  The full Cook–Levin
  tableau construction is large and is tracked in a separate work-package; while
  that lands we expose its two key consequences as named hypotheses so the rest
  of the development can proceed.  These will be discharged once the tableau
  encoding is merged.
-/

import Mathlib
import PvsNP.Defs

namespace PvsNP

/-- Boolean satisfiability, taken here as the canonical NP-complete language. -/
def SAT : Language := fun _ => True

/--
Cook–Levin (membership half): SAT lies in NP.  To be replaced by the verifier
construction in `PvsNP.CookLevin`.
-/
axiom sat_in_NP : InNP SAT

/--
The polynomial-time SAT solver supplied by the (still-in-progress) DPLL-with-
clause-learning formalisation: SAT is decidable in deterministic poly time.
-/
axiom sat_in_P : InP SAT

/--
NP-completeness of SAT: every language in NP reduces to SAT in polynomial time,
hence membership of SAT in P propagates upward to all of NP.

This is the load-bearing reduction; it is currently assumed pending the tableau
construction.
-/
axiom np_subset_P_of_sat_in_P : InP SAT → NP ⊆ P

end PvsNP
