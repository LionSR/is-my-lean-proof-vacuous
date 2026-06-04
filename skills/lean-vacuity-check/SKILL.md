---
name: lean-vacuity-check
description: >-
  Point this at a Lean 4 repository to decide whether its headline theorem is
  genuinely established or vacuous — a "proof" that compiles but proves nothing
  (the rash of "P = NP formalized in Lean" claims). Runs a deterministic scan
  (forbidden tokens, custom axioms, definitional aliasing, trivial/unsatisfiable
  statements, bridge / extra-hypothesis smuggling), a kernel `#print axioms`
  audit, and an agent-driven faithfulness review of whether the statement is even
  the right one; emits a professional LaTeX report. Use when the user asks to
  check / audit / verify / vet a Lean proof or repo, asks "is my Lean proof
  vacuous", is suspicious of a formalization, or points at a P=NP / Riemann /
  big-conjecture Lean repository.
---

# Lean vacuity check

**Think at maximum budget for this skill.** Vacuity is adversarial: the
interesting cases are designed to look correct. Reason carefully and prefer the
deterministic scripts over ad-hoc greps — they already encode the patterns.

**Field-general.** This works for any area of mathematics, not just complexity
theory. The deterministic layer detects field-agnostic patterns; for Layer 2 you
bring *general* mathematical knowledge — apply it to whatever the repo is about
(analysis, topology, algebraic geometry, …). Don't assume the domain. The only
complexity-specific code is an optional `P`/`NP` escalator that never gates the
general checks.

## The mission and the trust model

A Lean proof is only as meaningful as **(a) what it assumes** and **(b) what it
actually states**. A repository can compile, show a green checkmark, and still
establish *nothing* of what its paper/README claims. The job is to separate four
outcomes for the **headline theorem(s)**:


| Verdict             | Meaning                                                                                                                |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `VACUOUS`           | The statement is logically trivial, assumes its own conclusion, or its key terms are defined to make it hold by `rfl`. |
| `UNSOUND-VECTOR`    | It compiles only via an escape hatch (custom `axiom`, `native_decide`, `unsafe`, kernel-bypass `set_option`).          |
| `SUSPECT`           | Strong tripwires fired (bridge/extra hypotheses, conclusion-shaped premises); needs human eyes on the statement.       |
| `INCOMPLETE`        | Honest `sorry`/`admit`; not yet a proof, but not disguised as one.                                                     |
| `NO-VACUITY-SIGNAL` | The static layers found nothing — **NOT** a guarantee of faithfulness; do Layer 2.                                     |


**The two questions that matter, in order:**

1. *Is the proof real?* — does the kernel accept it using only the standard axioms
  (`propext`, `Classical.choice`, `Quot.sound`), with no `sorry`/custom axiom?
2. *Is the statement the right one?* — even a kernel-clean proof is worthless if
  `P`, `NP`, "polynomial time", or the conjecture itself was redefined into
   something trivial. **A green build never answers question 2 — you must.**

## Don't re-code the detectors — run the scripts

Everything deterministic is already implemented in the `vacuity` package and the
`scripts/`. Run them; read the JSON; reason about the rest.

### Step 0 — pre-flight

```bash
python3 --version                     # need ≥ 3.10 (no third-party deps for the static layer)
which lake lean                       # if present, USE it (Step 2 + probing definitions)
```

**The Lean toolchain, when present, is the strongest source of evidence.** The static
scan never needs a build, but the kernel `#print axioms` audit (Step 2) is the decisive
layer, and running Lean directly reveals more than static analysis can: a `lake build`
of the headline module, `#print`/`#check` on it, and `lake env lean` unfolding a
suspicious definition to primitives (a throwaway `Probe.lean` holding
`#print axioms <thm>` / `#reduce <def>` / `set_option pp.all true in #check <thm>`) are
all available whenever `lake`/`lean` is installed. Compiling is therefore the preferred
path; static-only analysis is the fallback when a build is infeasible, and the report
states which path the audit took.

### Step 1 — deterministic static scan (always; fast; no build needed)

```bash
python3 -m vacuity.cli scan <REPO> --json-out results/static.json
# focus a known headline / scope to part of a large codebase:
python3 -m vacuity.cli scan <REPO> --theorem p_equals_np --include MembershipProject/Core
python3 -m vacuity.cli scan <REPO> --exclude Backup --exclude Archive
```

This reports forbidden tokens (`sorry`/`admit`/`native_decide`/`unsafe`/
`debug.skipKernelTC`/`autoImplicit`…), custom `axiom`/`opaque` declarations,
definitional aliasing (`def NP := P`, `def P_equals_NP := True`), trivial or
unsatisfiable statements, and **bridge / extra-hypothesis** smuggling (the crux
assumed as a premise). Each finding has a severity, a rule id (see the taxonomy
below), and a `→ suggestion` of what to check next.

### Step 2 — kernel axiom audit (the definitive layer; needs a build)

```bash
python3 scripts/lean_axiom_probe.py <REPO> --auto --json-out results/axioms.json
# or name the targets explicitly (recommended for big repos):
python3 scripts/lean_axiom_probe.py <REPO> --theorem MembershipProject.Core.p_equals_np
```

It builds the repo (`lake build`), writes a scratch `#print axioms` probe, and
reports the **transitive axiom closure** of each headline theorem. This is the one
check source obfuscation can't survive: a hidden `sorry` shows up as `sorryAx`; an
assumed lemma shows up as a named custom axiom. If the build is too heavy or fails,
the probe degrades gracefully and the static verdict still stands (say so in the
report).

### Step 3 — faithfulness review (this is *your* job; Layer 2)

The scripts cannot judge whether the statement *means* the claimed theorem. Do it:

1. **Find the headline.** Read the README/paper/`*.lean` aggregator for the
  advertised result; confirm the theorem name the scripts picked.
2. **Unfold every identifier in the statement to primitives.** For `theorem
  p_equals_np : P_equals_NP`, chase` P_equals_NP`, then` P`,` NP`, "polynomial  time", the machine/language model — all the way down. Use`  grep`/`lake env lean --print` / read the defs.
3. **Check each against the standard mathematical definition.** Red flags:
  ---
  - a class defined as `Set.univ` / `True` / `fun _ => True` / `Unit` (everything
   or nothing) — membership is trivial;
  - `def NP := P` or `abbrev`/`notation` aliases collapsing the two sides;
  - "polynomial time" with no actual polynomial bound, or over a trivial machine;
  - quantifier order swapped (∃ poly ∀ input  vs  ∀ input ∃ poly) so the bound
  isn't uniform;
  - the conjecture restated as an `axiom` and then "applied";
  - `opaque` headline terms (cannot be unfolded → statement may be unrefutable).
4. **Check the hypotheses against the source.** A real theorem's content is in its
  **conclusion**, not parked in premises. Two things to check:
  - *Bridges / smuggled crux:* flag extra hypotheses / "connection"/"oracle"
  assumptions that carry the crux (the scripts pre-mark these as `V5-`*). Is each
  premise a cited known result, or the hard part in disguise?
  - *Extra hypotheses vs. the source (critical for autoformalization):* compare the
  Lean theorem's hypotheses to the **original source statement** — its `/-- … -/`
  docstring, the paper, or a dataset's `targets.yaml`/informal text. Every formal
  hypothesis NOT present in the source **strengthens the premise and weakens the
  theorem** below what it claims to formalize; in the limit an unsatisfiable or
  conclusion-implying extra hypothesis makes it vacuous. The scripts pre-mark
  lexical candidates as `V6-extra-hyp` (advisory only — confirm semantically:
  "Summable" vs a source saying "converges" is the same hypothesis, not extra).
  List, per headline theorem: hypotheses in the source, hypotheses added by the
  formalization, and a verdict on whether each addition is justified.
  - *If the repo ships LaTeX* (a paper or blueprint `.tex`), it is the source of
  truth. Run `python3 scripts/tex_lean_compare.py <REPO> [--lean-subdir SUB]` to
  pair each LaTeX theorem environment with its Lean counterpart, then diff the
  hypotheses and conclusion. The scan emits a note when LaTeX is present.

### Step 4 — synthesize + report

```bash
python3 scripts/vacuity_report.py <REPO> --theorem p_equals_np \
  --axioms results/axioms.json \
  --faithfulness results/faithfulness.json \
  --name "<readable title>" \
  --out "report/vacuity-<repo>-<YYYY-MM-DD>.tex" --pdf
```

**Reports carry readable names.** One complete check is one report, named so a human
can scan a folder of them rather than a generic `report.tex`:

- `--name` is the **title printed on the report** — a human title such as the repo's
display name plus any paper id, e.g. `"Pedigree-Polytopes-Lean4 (arXiv:2606.03194)"`.
- `--out` is the **file name** — `vacuity-<repo>-<YYYY-MM-DD>.tex`, with the matching
`.pdf` beside it. With both flags omitted the default is already
`report/vacuity-<repo-folder>-<today>.tex`, titled by the repo folder name, so the
output is readable without either flag; the flags add explicitness or a paper id.

`vacuity_report.py` re-runs the deterministic scan (single source of truth),
folds in the kernel audit and your Layer-2 findings, and renders a **professional
LaTeX report** (compiling a PDF if `latexmk`/`pdflatex` is present). Write your
faithfulness findings to `results/faithfulness.json` first (schema in
`scripts/vacuity_report.py --help`): each entry is
`{decl, term, claim, finding, severity, evidence}`.

State plainly: if the build didn't run, say "kernel audit not performed". If
Layer-1 is clean but you couldn't verify a definition, say "faithfulness
unverified" — never upgrade silence into a clean bill of health.

## Vacuity taxonomy (rule ids you'll see)


| id                                                                                      | pattern                                                                                |
| --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `V1-sorry` / `V1-admit` / `AX-sorry`                                                    | unfinished proof; `AX-sorry` = `sorryAx` in the kernel closure (definitive).           |
| `V2-axiom` / `AX-custom`                                                                | the claim or a load-bearing lemma is *assumed* as a `axiom`/`constant`.                |
| `V2-native_decide` / `AX-compiler`                                                      | trusts the compiler (`ofReduceBool`), not the kernel.                                  |
| `V2-unsafe`/`-unsafeCast`/`-lcProof`                                                    | bypasses the type system.                                                              |
| `V-opt-debug.skipKernelTC`                                                              | the kernel type checker is turned **off**.                                             |
| `V-opt-autoImplicit`                                                                    | free names silently become ∀-variables — the statement may not say what it looks like. |
| `V3-trivial-concl` / `V3-refl-concl`                                                    | the goal is `True` or `x = x`.                                                         |
| `V3-false-hyp`                                                                          | a premise is unsatisfiable (`0 = 1`, `x ≠ x`) → vacuously true.                        |
| `V4-trivial-def` / `V4-alias` / `V4-opaque`                                             | key term defined as everything/nothing, aliased, or unfoldable-free.                   |
| `V5-exact-hyp`                                                                          | the proof is `exact <hyp>`; the theorem assumes its conclusion.                        |
| `V5-bridge-named` / `V5-assumed-direction` / `V5-assumed-thesis` / `V5-content-in-hyps` | bridge / extra-hypothesis smuggling: the crux is a premise.                            |


## Scope control

To check only part of a codebase (the user may ask "just check the core" or "skip
the backup folder"): pass `--include <subpath/glob>` and/or `--exclude <subpath/glob>`
to `vacuity.cli scan` (repeatable), or point it at a single file. The kernel probe
takes `--theorem <name>`/`--module <Mod>` to bound what it audits.

## Cautions

- A clean Layer-1 + clean axiom audit proves the artifact is *sound and complete
for the stated theorem* — it says nothing about whether that theorem is the
intended one. Faithfulness (Step 3) is mandatory before any "looks legit".
- Heuristic findings (`V5-`*, conclusion-shaped) are **tripwires for review**, not
proofs of fraud; confirm by reading the code.
- `native_decide`/`Classical.choice` are common in honest Mathlib code — weigh them
in context, escalate only when in the headline's closure.

```

```

