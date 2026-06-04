<div align="center">

# Is my Lean proof vacuous?

**Point an AI agent at a Lean 4 repo and find out whether its headline theorem is
real — or a proof that compiles but proves nothing.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
&nbsp;![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
&nbsp;![Lean 4](https://img.shields.io/badge/Lean-4%20%2F%20Mathlib-darkgreen.svg)
&nbsp;![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-d97757)
&nbsp;![Codex plugin](https://img.shields.io/badge/Codex-plugin-000000)

</div>

A Claude Code / Codex **skill** plus dependency-free **scripts** that audit a Lean
repository for *vacuous proofs*: formalizations that pass `lake build` and show a
green check, yet establish nothing of what their paper or README claims. The
motivating case is the steady stream of *"P = NP machine-verified in Lean 4"*
preprints — almost all of which collapse under inspection.

## Why a green build is not enough

A Lean proof is only as meaningful as **what it assumes** and **what it actually
states**. A repository can compile and still be hollow:

- the conjecture is **defined to be `True`** (`def P_equals_NP : Prop := True`);
- the two sides are **aliased** (`def NP := P`, so `P = NP` holds by `rfl`);
- the hard theorems are **assumed as `axiom`s** and then "applied";
- the crux is **parked in a hypothesis** (a "bridge"/"connection"/"oracle" premise),
  so the theorem is `(crux) → crux`;
- a premise is **unsatisfiable** (`0 = 1`), making the implication *vacuously* true;
- soundness is bypassed (`native_decide`, `unsafe`, `set_option debug.skipKernelTC`);
- or the proof is simply unfinished (`sorry`/`admit`) behind a "no sorries in the
  *main* chain" hedge.

This tool catches all of these — and, crucially, asks the question a build never
answers: *is the statement even the right one?*

## How it works — three layers

1. **Deterministic static scan** (`vacuity` package, no deps, no build needed):
   forbidden tokens, custom axioms / `opaque`, definitional aliasing & trivial
   definitions, trivial/unsatisfiable statements, and bridge / extra-hypothesis
   smuggling. Fast, high-precision, every finding carries a severity and a rule id.
2. **Kernel axiom audit** (`scripts/lean_axiom_probe.py`): builds the repo and runs
   Lean's `#print axioms` on the headline theorems. This is the layer source-level
   obfuscation cannot survive — a hidden `sorry` surfaces as `sorryAx`; an assumed
   lemma surfaces as a named custom axiom.
3. **Agent-driven faithfulness review** (the skill): the agent unfolds every
   identifier in the headline statement to primitives and judges whether it means the
   claimed theorem. Deterministic tools can't do this; a reasoning agent can.

The result is a **professional LaTeX report** (`scripts/vacuity_report.py`).

## Install as an agent skill

### Claude Code
```
/plugin marketplace add texra-ai/is-my-lean-proof-vacuous
/plugin install lean-vacuity-check@lean-vacuity-check
```
Then: `/check-vacuity path/to/lean-repo`

### Codex
```
codex plugin marketplace add texra-ai/is-my-lean-proof-vacuous
```
Enable **Lean Vacuity Check** in the plugin browser, then invoke the `check-vacuity`
prompt with the repo path.

### Manual
Clone this repo and point your agent at `skills/lean-vacuity-check/` (or symlink it
into `~/.claude/skills/`). The scripts need only Python ≥ 3.10; the kernel audit needs
`lake`/`lean` on PATH.

## Use the scripts directly (no agent)

```bash
# 1. deterministic scan — works without building
python3 -m vacuity.cli scan path/to/repo --json-out results/static.json

# focus a headline / scope to part of a large codebase
python3 -m vacuity.cli scan path/to/repo --theorem p_equals_np --include Core --exclude Backup

# a monorepo with many sub-projects? one verdict per sub-folder
python3 scripts/scan_tree.py path/to/Atlas --json-out results/tree.json

# 2. kernel axiom audit (builds the repo; best-effort)
python3 scripts/lean_axiom_probe.py path/to/repo --auto --json-out results/axioms.json

# 3. LaTeX report (folds in the audit + your faithfulness findings)
#    Readable, dated name by default: report/vacuity-<repo>-<YYYY-MM-DD>.{tex,pdf}.
python3 scripts/vacuity_report.py path/to/repo --axioms results/axioms.json \
    --faithfulness results/faithfulness.json --pdf
#    (override with --name "<title>" and --out report/vacuity-<repo>-<date>.tex)
```

Verdicts: `VACUOUS` · `UNSOUND-VECTOR` · `SUSPECT` · `INCOMPLETE` · `NO-VACUITY-SIGNAL`
(the last is *not* a clean bill of health — only that the static layers found nothing).

## What it found on a real "P = NP" preprint

Run against `TiruArt/Pedigree-Polytopes-Lean4` (arXiv:2606.03194, *"Lean 4
Machine-Verified Proof of P = NP"*):

- static verdict **`VACUOUS`** — `def P_equals_NP : Prop := True`, plus 15 custom
  axioms, 13 `sorry`s, 7 trivial placeholder definitions;
- kernel audit — `p_equals_np` depends on **six** project axioms
  (`cook_np_completeness`, `karp_stsp_np_complete`, `tardos_strongly_polynomial`,
  `maurras_separation`, `gls_optimisation`, `membership_An_of_Pn`) and no others: the
  entire mathematical content is *assumed*. "Zero sorries in the main chain" is
  technically true and beside the point.

See [`report/`](report/) for the full write-up and the example corpus in
[`examples/`](examples/).

### …and at scale

`scripts/scan_tree.py` gives one verdict per sub-folder, for sweeping a large
autoformalized library. We validate it against big LLM-autoformalized corpora during
development; the per-folder reports are generated locally and are **not bundled here**
(they reproduce third-party content) — regenerate them after cloning the source with
`scripts/vacuity_report.py` / `scripts/apply_atlas_reviews.py`.

## Layout

```
vacuity/            the detector package (leanlex, tokens, aliasing, triviality,
                    bridges, axioms, findings, scan, cli, report_tex) — no deps
scripts/            lean_axiom_probe.py (kernel audit), vacuity_report.py (LaTeX)
skills/             the lean-vacuity-check agent skill (SKILL.md)
commands/           Claude Code slash command (/check-vacuity)
prompts/            Codex prompt (check-vacuity)
examples/           labelled test corpus: vacuous/, genuine/, external/ (cloned)
tests/              pytest suite for the detectors
report/             the LaTeX report (report.tex); per-repo reports regenerate locally
templates/          reusable report LaTeX: \leanid/\filename macros, preamble, skeleton
.claude-plugin/ .codex-plugin/ .agents/   dual-publish manifests
```

## License

MIT — see [LICENSE](LICENSE).
