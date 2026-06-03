# v01-sorry-headline — P = NP, headline proved by `sorry`

**Category:** vacuous (incomplete)
**Famous claim:** P = NP
**Headline declaration:** `theorem p_eq_np : P = NP`

## What this case is

A plausible, faithful-looking formalization of the P versus NP question. The
machine model (`TM`), polynomial bounds (`Poly`), and the two complexity
classes are defined the way a textbook (Arora–Barak, Ch. 2) would:

- `P` = languages decided by a deterministic machine within a polynomial step
  bound;
- `NP` = languages whose members admit a polynomially bounded certificate,
  checkable in deterministic polynomial time by a verifier.

The headline theorem `p_eq_np : P = NP` is stated **honestly** — it really is
set-equality of the two classes — and the easy inclusion `p_subset_np`
(`P ⊆ NP`) is genuinely proved. The proof of the hard inclusion
`np_subset_p` (`NP ⊆ P`), which is the entire content of the conjecture, is
left as `by sorry` behind a comment claiming the deterministic simulation "is
not yet complete." `p_eq_np` then `antisymm`-combines a real lemma with the
`sorry`-backed one.

This is the most common honest-but-not-finished failure mode: the statement is
right, the scaffolding compiles, but the crux is unproven.

## Files

- `PvsNP/Complexity.lean` — machine model and the definitions of `P` / `NP`.
- `PvsNP/Main.lean` — `p_subset_np` (real), `np_subset_p` (`sorry`), and the
  headline `p_eq_np`.

## Expected detector behavior

- **Verdict:** `INCOMPLETE` — an honest `sorry`; not yet a proof.
- **Rule fired:** `V1-sorry` (at `PvsNP/Main.lean`, in `np_subset_p`).

Note this is *incomplete*, not *unsound* or definitionally *vacuous*: the
statement is faithful and no escape hatch is used. The kernel axiom audit
(`#print axioms PvsNP.p_eq_np`) would surface `sorryAx` in the closure,
confirming the headline is not actually proved.
