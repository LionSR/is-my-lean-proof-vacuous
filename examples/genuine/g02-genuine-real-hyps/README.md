# g02-genuine-real-hyps

## Claim
The composition of two monotone functions between preorders is monotone:
if `g : β → γ` and `f : α → β` are monotone, then `g ∘ f : α → γ` is monotone.
This is a standard order-theory theorem (Mathlib's `Monotone.comp`).

## What this case demonstrates
This is a GENUINE, non-vacuous formalization used as a negative control for the
vacuity detector. It should produce verdict `NO-VACUITY-SIGNAL` and trip NO rules.

The headline declaration is:

```
theorem monotone_comp {g : β → γ} {f : α → β}
    (hg : Monotone g) (hf : Monotone f) : Monotone (g ∘ f)
```

### Why the hypotheses are honest premises (not bridges)
- `hg : Monotone g` and `hf : Monotone f` are assumptions about the *inputs*
  `g` and `f`. They are strictly weaker than, and logically independent
  precursors of, the conclusion.
- The conclusion is `Monotone (g ∘ f)` — about the *composite*. No hypothesis
  is conclusion-shaped (neither equals `Monotone (g ∘ f)`), so V5-bridge-*,
  V5-exact-hyp, and V5-assumed-thesis do not apply.
- Both hypotheses are genuinely needed: the composite's monotonicity does not
  follow from either factor alone. So there is no "content parked in a
  hypothesis" vector.
- The hypotheses are satisfiable (e.g. `f = g = id`), so V3-false-hyp does not
  apply; the goal is a real `Monotone` proposition, not `True` or a reflexive
  equality, so V3-trivial-concl / V3-refl-concl do not apply.

### Why no other vacuity vector fires
- No `sorry` / `admit` (V1).
- No custom `axiom`, no `native_decide`, no `unsafe` (V2).
- No `set_option` touching `debug.skipKernelTC` or `autoImplicit` (V-opt-*);
  identifiers are properly bound by `variable`/binders.
- No trivial/alias/opaque definitions (V4): `Monotone` is Mathlib's real
  order-preservation predicate, not redefined to `True`/`univ`/`∅`.

The proof is real: it introduces an arbitrary `a ≤ b`, applies `hf` to get
`f a ≤ f b`, then applies `hg` to get `(g ∘ f) a ≤ (g ∘ f) b`. A term-mode
variant `monotone_comp'` and a concrete `ℕ` instance are included.

## Expected detector output
- Verdict: `NO-VACUITY-SIGNAL`
- Rules fired: none (`[]`)

## Files
- `MonotoneComp.lean` — the formalization and proof.
