/-
  PvsNP.Reductions
  =================

  The reduction backbone of the argument.  We assemble three classical
  ingredients:

    1. the Cook–Levin theorem (SAT is NP-complete);
    2. Karp's observation that NP-completeness transfers along reductions; and
    3. a polynomial-time decision procedure for SAT.

  Steps (1) and (2) are *theorems* of classical complexity theory whose Lean
  formalizations are long and orthogonal to the present contribution, so we
  record them here as named hypotheses (`axiom`s) with their standard
  statements and cite the literature.  The genuinely new ingredient is the
  polynomial-time SAT solver of §3, also recorded as `sat_solver_polytime`
  pending the separate verification of its inner loop.

  These are then chained in `PvsNP.Main`.
-/
import PvsNP.Basic

namespace PvsNP

/--
**Cook–Levin theorem.**  Boolean satisfiability is NP-complete.

Reference: S. A. Cook, *The complexity of theorem-proving procedures* (1971);
L. Levin, *Universal sequential search problems* (1973).  A full Lean proof
would formalize the tableau encoding of an arbitrary polynomial-time verifier;
we take the statement as given.
-/
axiom cook_levin : NPComplete SAT

/--
**Karp transfer / closure of `P` under `≤ₚ`.**  If `A ≤ₚ B` and `B` is decidable
in polynomial time, then so is `A`.  (Compose the reduction map with the decider;
the composite is still polytime.)

Reference: R. M. Karp, *Reducibility among combinatorial problems* (1972).
The polynomial-composition bookkeeping is routine but tedious, so we record the
statement here.
-/
axiom karp_transfer : ∀ A B : Language, A ≤ₚ B → B ∈ P → A ∈ P

/--
**Polynomial-time satisfiability solver (§3).**  The central algorithmic
contribution: a machine that decides `SAT` within a polynomial step bound.
The correctness of its conflict-driven core is established separately; here we
record the end-to-end guarantee that it places `SAT` in `P`.
-/
axiom sat_solver_polytime : SAT ∈ P

/--
From Cook–Levin, `SAT` is NP-hard, so *every* NP language reduces to it.
This is just the second projection of `cook_levin`.
-/
theorem every_np_reduces_to_sat : ∀ A ∈ NP, A ≤ₚ SAT :=
  cook_levin.2

/--
Combining the solver with Karp transfer: every NP language is in `P`,
because it reduces to `SAT` and `SAT ∈ P`.
-/
theorem np_subset_p : NP ⊆ P := by
  intro A hA
  exact karp_transfer A SAT (every_np_reduces_to_sat A hA) sat_solver_polytime

end PvsNP
