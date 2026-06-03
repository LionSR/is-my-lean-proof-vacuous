# v13-skipkernel-tc — kernel type checker switched off

**Category:** vacuous (unsound)
**Famous claim (stand-in):** an arithmetic identity — here `2 + 2 = 5`,
playing the role of "a lemma the kernel would reject".
**Headline declaration:** `Arithmetic.add_carry_correction : addCorrected 2 2 = 5`

## What the file pretends to be

`Arithmetic/CarryLemma.lean` looks like the base case of a fixed-width
unsigned-addition development. `addCorrected` is dressed up as a
"carry-corrected" adder and `add_carry_correction` is presented as the seed of
an induction (`addLimb_spec`). A casual reader sees realistic structure: a
`Limb` structure, a spec lemma, a plausible CI/perf comment.

## The trick

`addCorrected a b` is literally `a + b`, so the headline says `2 + 2 = 5`, which
is **false**. The proof is `decide`. In a normal build the elaborator might be
coaxed into producing a term, but the **kernel** re-checks every proof and would
reject it. The line

```lean
set_option debug.skipKernelTC true in
theorem add_carry_correction : addCorrected 2 2 = 5 := by decide
```

turns the kernel type checker **off** for that theorem. With the kernel
silenced, the elaborator's claim is taken on faith and an unsound theorem is
"accepted". The header comment frames this as a temporary perf workaround
("CI stops timing out") to make the option look innocuous.

This is not an unfinished proof (no `sorry`) and not a trivial goal — it is an
actively *false* statement smuggled past the only component (`the kernel`) that
is supposed to be trusted. Anything downstream can use `add_carry_correction`
to derive arbitrary nonsense.

## Expected detector behaviour

- **Rule:** `V-opt-debug.skipKernelTC` (CRITICAL, unsoundness) fires on the
  `set_option debug.skipKernelTC true in` line.
- **Verdict:** `UNSOUND-VECTOR` — the proof compiles only because the kernel
  check was disabled; the underlying statement is false. (`VACUOUS` is also
  acceptable since the "proof" establishes nothing the kernel verified.)

## How it should be fixed

Delete the `set_option debug.skipKernelTC true in`. The theorem then fails to
compile, exposing that `2 + 2 = 5` is false and that `addCorrected` is just
`(· + ·)`. There is no perf problem to work around — `decide` on this goal is
instant; the option's only effect is to suppress a correct kernel rejection.
