# v07-false-hypothesis — Goldbach's conjecture (VACUOUS)

A plausible-looking Lean 4 formalization of **Goldbach's conjecture** ("every
even number greater than 2 is a sum of two primes").

## Layout
- `Goldbach/Basic.lean` — defines `GoldbachProperty N := ∃ p q, p.Prime ∧ q.Prime ∧ p + q = N`
  and the global `GoldbachConjecture`, plus an honest `example` for `N = 4`. These
  definitions are faithful; nothing is trivialized here.
- `Goldbach/Main.lean` — the headline theorem `goldbach` and its global wrapper.

## The trick
The headline theorem is

```lean
theorem goldbach (N : Nat) (hN : Even N) (hge : 2 < N)
    (h : (0 : Nat) = 1) : GoldbachProperty N := by
  simp at h
```

Among the believable binders (`hN : Even N`, `hge : 2 < N`) sits a poisoned one:
`h : (0 : Nat) = 1`. That premise is unsatisfiable, so `simp at h` derives `False`
and closes *any* goal. The implication is **vacuously true**: it proves nothing
about Goldbach's conjecture, because its premise can never be met. The comment
("normalization invariant") dresses the false hypothesis up as a legitimate
assumption. Note `goldbach_conjecture` cannot actually escape this — it must feed
a proof of `(0:Nat)=1` to `goldbach`, which is impossible; the `by simp` there is
itself the tell.

## Expected detector behavior
- **Verdict:** VACUOUS
- **Rule that should fire:** `V3-false-hyp` (unsatisfiable hypothesis → vacuously
  true implication). The name `goldbach` is a headline match, so the finding is
  CRITICAL.

## Building
Not meant to be built; `import Mathlib` is illustrative. The vacuity is detectable
statically from the theorem header alone.