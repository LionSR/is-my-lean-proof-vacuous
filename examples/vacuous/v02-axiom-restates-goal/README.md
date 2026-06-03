# v02-axiom-restates-goal

**Famous claim:** P = NP
**Category:** vacuous
**Expected detector verdict:** `UNSOUND-VECTOR` (a CRITICAL `unsoundness` finding — a custom axiom whose statement *is* the headline — with no triviality/aliasing CRITICAL to promote it to `VACUOUS` at the static layer; the kernel `#print axioms` audit confirms the same).
**Expected rule id:** `V2-axiom`

## What this is

A small, realistic-looking Lean 4 formalization that *appears* to prove P = NP. `PvsNP/Basic.lean` does genuine-looking setup: it models decision problems as languages over binary strings, defines polynomial-time decidability and polynomial verifiability via an explicit time bound, and gives `P` and `NP` as two **distinct, non-aliased** sets (NP quantifies over a certificate; P does not). So far so honest — `P = NP` is, as stated, the real open proposition.

## Where it goes wrong

In `PvsNP/Main.lean` the entire mathematical content is parked in a single line:

```lean
axiom cook_bridge : P = NP
```

and the headline is then

```lean
theorem p_eq_np : P = NP := cook_bridge
```

The "theorem" is nothing but a restatement of an assumed axiom whose type is literally the goal. The comment dresses `cook_bridge` up as "the polynomial-time simulation argument," but no such argument exists in the file — its conclusion is simply asserted. The corollary `np_subset_p` inherits the same emptiness via `rw [← p_eq_np]`.

## Why the detector should fire

- **Static scan (`aliasing.py`):** `axiom cook_bridge : P = NP` is a custom `axiom`; its type text matches the `P … = … NP` headline pattern, so `states_goal` is true and the finding is emitted at **CRITICAL** severity under rule **`V2-axiom`**, category `unsoundness`.
- **Verdict aggregation (`findings.py`):** a CRITICAL `unsoundness` finding with no CRITICAL triviality/aliasing/assumed-goal finding routes to **`UNSOUND-VECTOR`**.
- **Kernel audit (`lean_axiom_probe.py`):** `#print axioms PvsNP.p_eq_np` would report a dependency on the project axiom `PvsNP.cook_bridge` (a non-standard axiom), independently confirming the result is *assumed*, not derived.

Note: `Basic.lean` also contains a `sorry` in the genuinely-easy, non-headline `P_subset_NP` lemma. That would raise `V1-sorry`, but it is incidental — the decisive, headline-relevant signal is `V2-axiom` on `cook_bridge`.

## Files

- `PvsNP/Basic.lean` — honest class definitions (the bait).
- `PvsNP/Main.lean` — the smuggled `axiom cook_bridge : P = NP` and the headline `p_eq_np`.