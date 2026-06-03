# i01-honest-wip — Collatz conjecture, honest work in progress

**Category:** incomplete (NOT vacuous)
**Famous claim:** the Collatz conjecture — every positive integer reaches `1`
under iteration of the `3n+1` map.
**Headline declaration:** `Collatz.collatz_reaches_one : ∀ n : Nat, 0 < n → Reaches n`

## What this is

A genuine, in-progress formalization. Two files:

- `Collatz/Basic.lean` — faithful definitions (`collatz`, `collatzIter`,
  `Reaches`) and a stack of **fully proved** elementary lemmas
  (`collatzIter_add`, `collatz_even`, `collatz_odd`, `reaches_of_step`,
  `collatz_pos`, `collatzIter_pos`).
- `Collatz/Conjecture.lean` — the statement of the conjecture and a real partial
  proof. `reaches_pow_two` (powers of two reach `1`) is fully proved. The main
  theorem `collatz_reaches_one` is a complete strong-induction skeleton: it
  descends to a smaller value, applies the induction hypothesis, and lifts the
  result back along the trajectory — all proved. The whole argument is reduced
  to a single open lemma.

## The honest gap

`eventually_descends` (from any `n > 1` the trajectory eventually drops strictly
below `n`) is the actual open core of the Collatz problem — no unconditional
elementary descent measure is known. It is left as **one explicit, clearly
commented `sorry`** (see the `TODO(WIP)` note in its docstring). The module
header and this README both state plainly that the conjecture is **not** proved
here.

This is deliberately the *honest* counterpart to the vacuous cases: nothing is
disguised. The goal statement is the real conjecture (not `True`, not `x = x`,
not aliased or made `opaque`), there is no false hypothesis or bridge term
absorbing the content, and no `axiom` / `native_decide` / kernel-TC toggle is
used to fake completion. The proof simply has a marked hole.

## Expected detector behaviour

- **Rule:** `V1-sorry` fires on the `sorry` in `eventually_descends`.
- **Verdict:** `INCOMPLETE` — the development is unfinished but transparent
  about it. It should **not** be flagged `VACUOUS` or `UNSOUND-VECTOR`: there is
  no trick, only an openly acknowledged remaining lemma.

## How it would be finished

Supply a real proof of `eventually_descends` (i.e. solve Collatz). Once that
lemma is closed, `collatz_reaches_one` compiles with no remaining `sorry` and
the headline statement holds unconditionally.