# v10-assumed-direction — Twin Prime Conjecture (assumed hard direction)

## Claim under test
The **twin prime conjecture**: there are infinitely many primes `p` such that `p + 2`
is also prime, formalized as `Set.Infinite (setOf TwinPrimes.IsTwinPrime)`.

## What this repo looks like
A small, plausible project. `TwinPrimes/Basic.lean` introduces the genuine predicates
(`IsTwinPrime`, `IsAlmostTwinPrime`, and the spelled-out infinitude statements).
`TwinPrimes/Main.lean` states `twin_prime_conjecture` with a real, non-trivial
conclusion and a tidy one-line proof following the well-known "Chen → twin" reduction.

## Why it is vacuous
The headline statement is true and useless. The whole mathematical content has been
parked in a hypothesis:

```
(key : Set.Infinite (setOf IsAlmostTwinPrime) → Set.Infinite (setOf IsTwinPrime))
```

This `key` *is* the open problem: upgrading the infinitude of Chen-style almost-twin
primes (a known theorem) to the infinitude of genuine twin primes is precisely what
nobody knows how to do. The proof `exact key chen` merely applies the assumed
implication. The theorem really says `(crux : Hard) → Hard`, which holds for any
`Hard` whatsoever. Renaming `key` to anything, the codomain of the hypothesis is
*identical* to the goal, so the proof is content-free.

The binder name `key` also advertises it as the crux, and the standalone `chen`
input is a (here unproven) cited result, so even the antecedent of `key` is assumed.

## Expected detector behaviour
- **Verdict:** `SUSPECT` (strong assumed-goal tripwires; needs human review — the
  statement is well-typed and the conclusion is non-trivial, so it is not auto-`VACUOUS`).
- **Rules fired:**
  - `V5-assumed-direction` — hypothesis `key : … → Set.Infinite (setOf IsTwinPrime)`
    whose codomain covers the conclusion; the hard direction is assumed, not proved.
  - `V5-bridge-named` — substantive propositional hypothesis whose binder name (`key`)
    flags it as the bridge/crux.

## Notes
No `sorry`, no `axiom`, no `native_decide`, no soundness escape hatches: this is the
subtle, common failure mode where a compiling proof assumes its own hard implication.
`import Mathlib` is used for `Set.Infinite`/`Nat.Prime` but the case is not meant to
be built; it is a static-analysis fixture.