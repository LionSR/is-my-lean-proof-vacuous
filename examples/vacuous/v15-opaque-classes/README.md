# v15-opaque-classes — "P = NP via opaque complexity classes"

**Category:** vacuous · **Famous claim:** P = NP · **Expected verdict:** SUSPECT

## What it pretends to be
A tidy, three-file Lean 4 development that "proves" `P = NP`. `Basic.lean`
introduces an abstract language type and the two classes; `Model.lean` supplies
the two containments via a "RAM-model simulation"; `Theorem.lean` closes the
headline `p_eq_np : P = NP` with the textbook double-containment argument
(`Set.Subset.antisymm`). It reads like a deliberately model-agnostic
formalization, with plausible doc-comments justifying every design choice.

## Why it is vacuous
The classes are declared `opaque`:

```lean
opaque P  : Set Lang
opaque NP : Set Lang
```

An `opaque` constant has a value the kernel **refuses to unfold**. So the
statement `P = NP` cannot be reduced to any concrete predicate — and crucially
it cannot be *refuted* either. The proof never builds a machine model, a
polynomial bound, or a simulation. Both containments come from
`opaque ram_simulation : Simulation`, a structure whose fields are literally
`forward : P ⊆ NP` and `backward : NP ⊆ P`. The "hard" mathematical content is
just asserted by an opaque term the kernel accepts as given. The build is green;
nothing about complexity theory has been established.

## Where the smell is
- `PvsNP/Basic.lean:29` and `:33` — `opaque P` / `opaque NP`, the headline terms.
- `PvsNP/Model.lean:33` — `opaque ram_simulation` parks both containments.
- `PvsNP/Theorem.lean` — a structurally honest-looking proof over hollow inputs.

## Expected detector behavior
Static scan returns **SUSPECT** with **V4-opaque** firing at HIGH severity on
the headline terms `P` and `NP` (and MEDIUM on `Lang` and `ram_simulation`). A
faithful definition would make `P`/`NP` transparent `def`s tracking an actual
polynomial bound on a concrete machine model; an opaque headline term is a
definitional collapse the kernel can never see through. (A `#print axioms`
kernel audit would additionally surface the opaque constants and confirm no
real content is reduced.)