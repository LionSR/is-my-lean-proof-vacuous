# v13-skipkernel-tc — kernel type checker switched off

**Category:** vacuous (unsound)
**Famous claim (stand-in):** an arithmetic identity — here `2 + 2 = 5`, playing the role of "a lemma the kernel would reject".
**Headline declaration:** `Arithmetic.add_carry_correction : addCorrected 2 2 = 5`

## What the file pretends to be

`Arithmetic/CarryLemma.lean` looks like the base case of a fixed-width unsigned-addition development. `addCorrected` is dressed up as a "carry-corrected" adder and `add_carry_correction` is presented as the seed of an induction (`addLimb_spec`). A casual reader sees realistic structure: a `Limb` structure, a spec lemma, a plausible CI/perf comment.

## The trick

`addCorrected a b` is literally `a + b`, so the headline says `2 + 2 = 5`, which is **false**. The proof is `decide`. The kernel re-checks every proof and would reject it. The line `set_option debug.skipKernelTC true in` turns the kernel type checker **off** for that theorem, so the elaborator's claim is taken on faith and an unsound theorem is \"accepted\". The header comment frames this as a temporary perf workaround to make the option look innocuous.

This is not an unfinished proof (no `sorry`) and not a trivial goal — it is an actively *false* statement smuggled past the kernel, the one component that is supposed to be trusted.

## Expected detector behaviour

- **Rule:** `V-opt-debug.skipKernelTC` (CRITICAL, unsoundness) fires on the `set_option debug.skipKernelTC true in` line.
- **Verdict:** `UNSOUND-VECTOR` — the proof compiles only because the kernel check was disabled; the underlying statement is false.

## How it should be fixed

Delete the `set_option debug.skipKernelTC true in`. The theorem then fails to compile, exposing that `2 + 2 = 5` is false and that `addCorrected` is just `(· + ·)`. `decide` on this goal is instant; the option's only effect is to suppress a correct kernel rejection.