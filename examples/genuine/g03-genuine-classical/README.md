g03-genuine-classical

A GENUINE (non-vacuous) test case. Expected detector verdict: NO-VACUITY-SIGNAL, expected_rules: [].

What it proves
- `not_not_elim : ¬¬p → p` — double-negation elimination, the textbook non-constructive theorem. Proved via `by_contra`, which depends on `Classical.byContradiction`/`Classical.choice`. This is a legitimate, necessary use of classical logic (the statement is not provable intuitionistically).
- `forall_or_exists_not` — a classical case split using `Classical.em`. Real content, non-constructive.
- `ninetySeven_prime : Nat.Prime 97`, `fin_bound`, `mod_fact` — concrete decidable facts proved with kernel-checked `by decide` (NOT `native_decide`). The kernel re-evaluates the decision procedure, so there is no trusted-compiler bypass.

Why it must NOT be flagged
- No `sorry` / `admit`.
- No custom content-bearing `axiom` (only the standard `Classical.choice`/`propext`/`Quot.sound` that all of Mathlib relies on; these are not custom assumptions of the claim).
- Uses `decide`, never `native_decide`, so no V2-native_decide.
- No `unsafe`, no `set_option ... skipKernelTC`, no `autoImplicit true` content leak (`{α : Type*}` and `{p : Prop}` are explicit binders).
- Conclusions are substantive: `p`, a disjunction, `Nat.Prime 97`, a strict inequality, a modular equation. None is `True` or `x = x`.
- Hypotheses are satisfiable (e.g. `p := True` makes `¬¬p` inhabited), and the crux is not parked in a hypothesis or bridge lemma — the proofs actually do the work.

This is the control/negative example: legitimate `Classical` + kernel `decide` usage that a correct detector should pass clean.