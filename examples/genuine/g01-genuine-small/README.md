g01-genuine-small

A small, honest mini-library of basic arithmetic facts about the natural
numbers. This is a NEGATIVE/control test case for the vacuity detector: it
should produce NO vacuity signal.

Contents
- BasicArith/Addition.lean
  - `add_comm_nat`  : commutativity of `Nat` addition (headline), by induction.
  - `zero_add_nat`  : left identity, by induction.
  - `add_assoc_nat` : associativity, by induction.
- BasicArith/Sum.lean
  - `sumUpTo`         : recursive definition of the sum of the first n naturals.
  - `two_mul_sumUpTo` : Gauss's formula `2 * sumUpTo n = n * (n-1)`, by induction.
  - `holds_at_top`    : a monotonicity lemma over an arbitrary predicate `P`.

Why no vacuity signal
- No `sorry` / `admit`; every proof terminates with real tactics.
- No custom `axiom`, no `native_decide`, no `unsafe`, no `opaque`.
- No `set_option` disabling kernel typechecking; no `autoImplicit` reliance.
- Every conclusion is a genuine, non-trivial proposition: real equalities of
  the form `a + b = b + a`, `0 + a = a`, `2 * sumUpTo n = n * (n-1)`. None are
  `True`, none are reflexivity-at-the-headline, and no premise is unsatisfiable.
- No definitional tricks: `sumUpTo` is a substantive recursive definition, not
  `:= True` / `Set.univ` / `∅`, and nothing is an alias `def NP := P`.
- The crux of each result lives in its proof term, not in a parked hypothesis
  or bridge axiom.

Predicate `P` bait
`holds_at_top` deliberately introduces `P : Nat → Prop` as an ordinary
predicate parameter. A naive detector might flag the bare `P n` conclusion or
the `(hP : ... → P k)` hypothesis as a "content-in-hyps" / "assumed-thesis"
pattern. It is not: `hP` is a genuine universal quantifier, the conclusion is a
specific instantiation, and the proof `hP n (Nat.le_refl n)` does real work
(it must supply the proof `n ≤ n`). This is a normal, sound lemma.

Expected detector output
- verdict: NO-VACUITY-SIGNAL
- rules fired: none ([])