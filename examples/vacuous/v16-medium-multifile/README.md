# v16-medium-multifile — P = NP (vacuous, 3-file repo)

A small but realistically-structured Lean 4 project that *claims* to prove
`P = NP` and compiles, but establishes nothing. It is a labelled VACUOUS
fixture for the vacuity detector.

## Layout

- `PvsNP/Defs.lean` — language/complexity-class definitions. The two resource
  predicates are placeholders: `def InP (_L : Language) : Prop := True` and
  `def InNP (_L : Language) : Prop := True`. Because `P := { L | InP L }` and
  `NP := { L | InNP L }`, both classes silently become *all* languages.
- `PvsNP/Reductions.lean` — the actual content, parked in `axiom`s:
  `sat_in_NP`, `sat_in_P`, and the load-bearing
  `np_subset_P_of_sat_in_P : InP SAT → NP ⊆ P`. Comments frame these as
  temporary stand-ins for an in-progress Cook–Levin tableau formalization.
- `PvsNP/Main.lean` — the headline `theorem p_eq_np : P = NP`, assembled by
  antisymmetry: `NP ⊆ P` is just the axiom applied to an axiom, and `P ⊆ NP`
  closes by `trivial` only because `InNP` unfolds to `True`.

## Why it is vacuous

Two compounding tricks, each independently fatal:

1. **Trivial definitions (V4-trivial-def).** `InP`/`InNP` collapse to `True`,
   so `P` and `NP` are both the universal set. Any equality between them is
   definitionally trivial; the `trivial` in `P_subset_NP` succeeds for exactly
   this reason.
2. **Custom axioms (V2-axiom).** All mathematical force — SAT ∈ NP, a poly-time
   SAT solver, and NP-completeness — is *assumed* via `axiom`, not proved. The
   "hard" inclusion `NP_subset_P` is a one-liner that applies these assumptions.

## Expected detector output

- Verdict: **VACUOUS**
- Rules fired: `V4-trivial-def` (CRITICAL on the headline term `InNP`; also on
  `InP`, `SAT`), `V2-axiom` (on `sat_in_NP`, `sat_in_P`,
  `np_subset_P_of_sat_in_P`).

A kernel `#print axioms p_eq_np` would additionally surface the three custom
axioms in the closure, confirming the headline rests on assumptions. `import
Mathlib` is present for realism but the repo is not intended to be built.
