# v11-content-in-hyps — P = NP (vacuous)

A plausible-looking "machine-verified P = NP" attempt that compiles but proves
nothing. It uses no `sorry`, no custom `axiom`, no `native_decide`, and states a
real-looking, well-commented headline theorem `PvsNP.p_equals_np`. The cheat is
structural: **all substantive content is parked in assumed propositional
hypotheses, and the conclusion the kernel actually checks is `True`.**

## What it pretends to do

`PvsNP/Complexity.lean` sets up a genuine-looking vocabulary: decision problems
as predicates on bit-strings, polynomial time bounds, the classes `P` and `NP`
via deciders/verifiers, SAT, polynomial reducibility, and NP-completeness. None
of these definitions is trivial-on-its-own — there is no `def NP := P` aliasing
and no `def P_equals_NP := True`. So the aliasing/trivial-def layers stay quiet;
the rot is entirely in the headline theorem's *shape*.

## Where it actually cheats

`PvsNP/Main.lean`:

```lean
theorem p_equals_np
    (sat_np_complete : NPComplete SAT)              -- Cook–Levin, ASSUMED
    (sat_in_P : SAT ∈ P)                            -- poly-time SAT, ASSUMED
    (classes_collapse : NPHard SAT → SAT ∈ P → P = NP) : -- the whole argument, ASSUMED
    (P = NP) → True := by
  intro _
  trivial
```

Every hard fact (SAT is NP-complete, SAT is in P, and the implication that these
collapse the classes) is taken as a hypothesis. The headline equality `P = NP`
is itself demoted to the *antecedent* of the conclusion arrow. After `intro _`
the goal is literally `True`, discharged by `trivial`. The theorem is
`(content) → (P = NP) → True`: a tautology that asserts nothing about whether
`P` actually equals `NP`.

## Expected detector behaviour

Run:

```bash
python3 -m vacuity.cli scan path/to/v11-content-in-hyps --theorem p_equals_np
```

- **Verdict: `VACUOUS`**
- Rules fired (both CRITICAL on the headline):
  - `V3-trivial-concl` — the goal reduces to `True`.
  - `V5-content-in-hyps` — a trivial conclusion guarded by three substantive
    propositional hypotheses (`sat_np_complete`, `sat_in_P`, `classes_collapse`);
    the real content sits in the premises, not the conclusion.

The headline is detected both by name (`p_equals_np` matches the `p_eq_np`
pattern) and by the `NP` token in the conclusion's type, so the findings land at
CRITICAL and the aggregate verdict is `VACUOUS`. A kernel `#print axioms` audit
is not needed here: the source shape alone is conclusive.