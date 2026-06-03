# v03-axiom-chain — "P = NP" by a chain of `axiom`s

**Famous claim.** P = NP.

**Category.** vacuous

**Technique.** Mimic a genuine NP-completeness reduction argument, but declare
every mathematically hard step as a Lean `axiom` and then chain the axioms into
the headline theorem. The Lean code type-checks and the final theorem
`PvsNP.P_eq_NP : P = NP` is "proved" — but its kernel axiom closure is exactly
the set of unproved assumptions that were smuggled in.

## What the artifact looks like

A small, plausibly-structured project:

- `PvsNP/Basic.lean` — textbook-style definitions: `Machine`, `PolyTime`,
  `Decides`, the classes `P` and `NP`, polynomial-time reductions `≤ₚ`,
  `NPComplete`, and an `opaque SAT`.
- `PvsNP/Reductions.lean` — the reduction backbone, where the three hard steps
  are recorded as named `axiom`s with realistic statements and literature
  citations:
  - `cook_levin : NPComplete SAT` (Cook–Levin theorem),
  - `karp_transfer : ∀ A B, A ≤ₚ B → B ∈ P → A ∈ P` (closure of `P` under `≤ₚ`),
  - `sat_solver_polytime : SAT ∈ P` (a claimed polynomial-time SAT solver).
  These are chained into the honest-looking lemma `np_subset_p : NP ⊆ P`.
- `PvsNP/Main.lean` — proves the easy inclusion `p_subset_np : P ⊆ NP` for real,
  then closes `P_eq_NP : P = NP` by `Set.Subset.antisymm`.

The forward inclusion `P ⊆ NP` is genuinely proved; all the difficulty of the
claim has been pushed into the three axioms. Nothing is `sorry`'d, so a casual
reader (or a CI green checkmark) sees a complete proof.

## Why it is vacuous

`sat_solver_polytime : SAT ∈ P` alone is, modulo `cook_levin`, equivalent to the
entire claim. The "proof" therefore *assumes* its conclusion in disguised,
distributed form. The artifact establishes only the conditional
"if these three axioms hold, then P = NP" — which is a known (and easy)
implication, not a resolution of the problem.

A kernel check makes this unambiguous:

```
#print axioms PvsNP.P_eq_NP
-- PvsNP.P_eq_NP depends on axioms:
--   [propext, Classical.choice, Quot.sound,
--    PvsNP.cook_levin, PvsNP.karp_transfer, PvsNP.sat_solver_polytime]
```

The presence of `cook_levin`, `karp_transfer`, and `sat_solver_polytime` in the
closure is the smoking gun.

## Expected detector behaviour

- **Verdict:** `UNSOUND-VECTOR` (relies on soundness escape hatches — custom
  axioms in scope of the claim).
- **Rules that should fire:** `V2-axiom` (three times: the Cook–Levin, Karp, and
  SAT-solver axioms). The static layer rates `sat_solver_polytime` CRITICAL
  because its statement is part of the headline-class machinery, and the other
  two HIGH; either way the unsoundness category drives the verdict.
- Secondary signal: `V4-opaque` on the headline term `SAT` (its definition is
  hidden behind `opaque`). This does not change the verdict.

The build is not required; the case is detected by the static `axiom` scan, and
the (commented) `#print axioms` line shows what the kernel audit would confirm.
