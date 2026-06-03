# v09-bridge-hypothesis — "P = NP" with the crux parked in a bridge hypothesis

**Famous claim.** P = NP (every NP language is in P).

**Category.** vacuous

**Technique.** *Bridge / oracle hypothesis* (the V5 family). The development
type-checks, uses no `sorry`, no custom `axiom`, no `native_decide`, and states
a real-looking theorem `p_eq_np`. It cheats by moving the entire mathematical
difficulty into an *extra hypothesis* whose binder name openly advertises it as
the crux:

```lean
theorem p_eq_np
    (n : Nat) (hn : 0 < n)
    (cert : SatReductionCert n)
    (bridge : SatReductionCert n →
        SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n) :
    SatDecidedInPolyTime n ∧ SatInPClass n ∧ NPCollapsesToP n :=
  bridge cert
```

The proof body is literally `bridge cert`: it applies the assumed implication
to the (trivially-inhabited) certificate. The theorem actually proved is the
tautology `(A → B) → B`-shaped statement `… → (Hard) → Hard`. Nothing about
P versus NP is established — the hard step "a polynomial-time SAT solver exists"
is *assumed* as the codomain of `bridge`, not proved.

Two flavours are included:
- `p_eq_np` — the bridge codomain is spelled out as a conjunction, so the
  conclusion and the bridge's codomain share their salient tokens verbatim.
- `p_eq_np'` — the same trick behind the named predicate `PeqNPat n`.

The supporting file `Complexity/Basic.lean` builds plausible, kernel-transparent
definitions of `InP`, `InNP`, `Decides`, `NPComplete`, and `SAT`, so the
artifact reads like a genuine attempt rather than a toy.

## Expected detector behaviour

- **Verdict: `SUSPECT`** — strong tripwires fire; the headline statement needs
  manual review (it is not an outright soundness escape hatch like an axiom or
  `sorry`, so it is not `UNSOUND`).
- **Rules that should fire:**
  - `V5-bridge-named` — hypothesis `bridge` is a substantive proposition whose
    binder name advertises it as the crux.
  - `V5-assumed-direction` — `bridge : … → B` where the codomain `B` covers the
    theorem's conclusion, so the proof finishes by merely applying it; the hard
    implication is assumed, not proved.

## Why it is vacuous

`p_eq_np` proves `P → P` for the proposition `P = "SAT solved in poly time ∧
SAT ∈ P ∧ NP ⊆ P"`. Given any inhabitant of `bridge`, that inhabitant *is*
already a proof of P = NP; the theorem contributes nothing. Since no `bridge`
is ever constructed (it is a free hypothesis), the claim "P = NP" is never
discharged. This is the single most common way a compiling Lean file can
"prove" a famous open problem while proving nothing.
