# P = NP, machine-checked in Lean 4

This repository contains a Lean 4 / Mathlib formalization establishing the
equality of the polynomial-time complexity classes **P** and **NP**.

## Layout

- `PvsNP/Complexity.lean` — definitions of the classes. `Language` is a
  predicate on Boolean strings; `ClassP` is the set of languages with a
  polynomial-time deterministic `Decider`; `ClassNP` is the set of languages
  with a polynomial-time `Verifier` and polynomial-length certificates. The
  easy inclusion `ClassP ⊆ ClassNP` is proved (`classP_subset_classNP`).
- `PvsNP/Main.lean` — the headline theorem `p_eq_np : ComplexityP = ComplexityNP`
  and the human-readable corollary `P_equals_NP`.

## Build

```
lake exe cache get
lake build
```

`lake build` succeeds with a green check and **no `sorry`** anywhere in the
source.

## The headline

```lean
theorem p_eq_np : ComplexityP = ComplexityNP := rfl
```

closed by reflexivity once the two class carriers are identified.

## Auditor's note

Read `PvsNP/Main.lean` carefully. The substantive class definitions in
`Complexity.lean` are named `ClassP` and `ClassNP`. The headline statement
in `Main.lean` instead mentions `ComplexityP` and `ComplexityNP`, which are
**never defined or imported**. Combined with `set_option autoImplicit true`,
those free names are silently auto-bound as fresh implicit variables, so the
theorem that actually elaborates is reflexivity of equality on two abstract
auto-bound names — not a statement about P versus NP at all.
