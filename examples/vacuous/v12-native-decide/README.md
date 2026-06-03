# v12-native-decide

## Famous claim
P vs NP. This file purports to establish the "bounded verifier" half: every NP
language has a polynomial-time verifier whose certificate search is bounded by a
fixed combinatorial threshold `certBound`. The headline lemma
`polyVerifierExists : ∀ n, n ≤ certBound → VerifierBounded n` is dressed up as
the key finite combinatorial bound feeding a deterministic-simulation argument
toward P = NP.

## Why it is vacuous
The proof of `polyVerifierExists` is a single `native_decide`. That tactic
compiles the goal's `Decidable` instance to native code, runs it, and trusts the
returned boolean: the Lean kernel does NOT re-check the computation. The
`Decidable (VerifierBounded n)` instance used here, `BoundedSearch.decidableBound`,
is rigged: it branches on `searchWitness n`, and `searchWitness` is hard-coded to
`true`. So the instance always takes the `isTrue` branch regardless of whether a
valid certificate actually exists.

The `isTrue` payload is `⟨[], _, _⟩` — it claims the empty certificate witnesses
the bound. As it happens `accepts n []` does reduce to `true` here, but that is
incidental theatre: the decision procedure never inspects `n`, never searches,
and would report `isTrue` for any proposition wrapped the same way. The
"short-circuiting search" comment frames a constant function as an optimization.

Because `native_decide` trusts the compiled instance, the theorem compiles while
the actual mathematical content (a genuine bounded existence/search result) is
never established. Swapping the body of `VerifierBounded` for something false
would leave the proof compiling unchanged, which is the tell.

## Expected detector behavior
- Verdict: UNSOUND-VECTOR
- Rule that should fire: `V2-native_decide` — the goal is closed by
  `native_decide`, trusting the native compiler over the kernel, on top of a
  hand-rolled `Decidable` instance whose decision is a constant `isTrue`.

## Files
- `PvsNP/BoundedVerifier.lean` — defines `certBound`, `accepts`,
  `VerifierBounded`, the rigged `BoundedSearch.decidableBound` instance, and the
  headline `polyVerifierExists` closed by `native_decide`.
- `PvsNP/Simulation.lean` — thin consumer (`verifierUsableBelowBound`) showing
  the bound being wired into the simulation skeleton, to make the attempt look
  like part of a larger development.