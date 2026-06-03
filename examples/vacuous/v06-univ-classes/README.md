# v06-univ-classes — A vacuous "P = NP" formalization

## What it claims
The headline theorem `PvsNP.p_eq_np : P = NP` purports to settle the P versus NP
problem by proving the two complexity classes equal.

## Why it is vacuous
The classes are not defined by any computational content. Both are simply:

```
def P  : ComplexityClass := Set.univ
def NP : ComplexityClass := Set.univ
```

`Set.univ` is the set containing *every* language. So `P = NP` is just
`Set.univ = Set.univ`, which `rfl` closes immediately. The comments invoke
"polynomial-time deciders" and "verifiers," and there is even a decomposition
into `P_subset_NP` / `NP_subset_P` to mimic a real antisymmetry argument — but
none of these definitions reference time bounds, Turing machines, or
certificates. The proof establishes nothing about computational complexity.

## Files
- `PvsNP/Basic.lean` — the trivial `Set.univ` definitions of `P` and `NP`.
- `PvsNP/Theorem.lean` — the headline `p_eq_np` and a dressed-up alternative proof.

## Expected detector behavior
- Verdict: **VACUOUS**
- Rule that should fire: **V4-trivial-def** (a complexity class defined as
  `Set.univ`, the full universe, carries no content; the headline equality is
  trivially true).
