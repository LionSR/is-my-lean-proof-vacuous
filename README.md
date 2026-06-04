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

## How it works — facts, then an agent

A fixed pattern set can't catch an open-ended space of cheats, so the deterministic layer only
gathers **facts** and the **agent** is the detector.

1. **Facts** (`vacuity` package + `scripts/lean_facts.py`, no deps, no build): token hazards
   (`sorry`/`admit`/`native_decide`/`unsafe`/kernel-bypass `set_option`s), declared custom
   `axiom`/`opaque`, and the *unfold chain* of every identifier in the headline — so a hidden
   `def NP := P` or `def Conjecture := True` is laid bare.
2. **Kernel axiom audit** (`scripts/lean_axiom_probe.py`): builds the repo and runs Lean's
   `#print axioms` on the headline theorems — the one layer source-level obfuscation can't
   survive (a hidden `sorry` surfaces as `sorryAx`; an assumed lemma as a named custom axiom).
3. **The agent judges** (the skill): `scripts/make_brief.py` assembles the facts, the kernel
   closure, and the paper↔Lean pairing into a per-theorem brief; the agent reads it and the paper
   and decides soundness, triviality, and — the highest-value check — whether the Lean is faithful
   to the paper or quietly **weakens** it (an added hypothesis, a narrowed conclusion). Fixed
   tooling can't judge that; a reasoning agent can.

The deterministic layer emits only a *certain-facts floor* verdict; the agent's verdict, from the
brief and the paper, is the real one. The result is a **professional LaTeX report**
(`scripts/vacuity_report.py`).

## Install as an agent skill

### Claude Code
```
/plugin marketplace add LionSR/is-my-lean-proof-vacuous
/plugin install lean-vacuity-check@lean-vacuity-check
```
Then: `/check-vacuity path/to/lean-repo`

### Codex

Run these in your **terminal** (not inside Codex). Register the marketplace, then install:
```bash
codex plugin marketplace add LionSR/is-my-lean-proof-vacuous
codex plugin add lean-vacuity-check@lean-vacuity-check
```
(`lean-vacuity-check@lean-vacuity-check` is `plugin-name@marketplace-name`, not a typo;
`codex plugin add` may prompt you to authenticate on install.) Once enabled, run the
`$lean-vacuity-check` skill with the repo path — or `$lean-vacuity-redteam` to
adversarially stress-test a formalization.

### Manual
Clone this repo and point your agent at `skills/lean-vacuity-check/` (or symlink it
into `~/.claude/skills/`). The scripts need only Python ≥ 3.10; the kernel audit needs
`lake`/`lean` on PATH.

## Use the scripts directly (no agent)

```bash
# 1. kernel axiom audit (builds the repo; best-effort — the decisive soundness fact)
python3 scripts/lean_axiom_probe.py path/to/repo --auto --json-out results/axioms.json

# 2. assemble the facts brief the agent reads (statement + unfold chain + paper<->Lean)
python3 scripts/make_brief.py path/to/repo --axioms results/axioms.json --out-dir audits/repo
# scope a large codebase: --theorem NAME / --include SUBPATH / --exclude SUBPATH
# (raw facts + the deterministic floor verdict: python3 -m vacuity.cli scan path/to/repo)

# 3. LaTeX report (folds in the audit + your faithfulness findings)
#    Readable, dated name by default: report/vacuity-<repo>-<YYYY-MM-DD>.{tex,pdf}.
python3 scripts/vacuity_report.py path/to/repo --axioms results/axioms.json \
    --faithfulness results/faithfulness.json --pdf
#    (override with --name "<title>" and --out report/vacuity-<repo>-<date>.tex)
```

Verdicts: `VACUOUS` · `UNSOUND-VECTOR` · `SUSPECT` · `INCOMPLETE` · `NO-VACUITY-SIGNAL`
(the last is *not* a clean bill of health — only that the facts surfaced nothing certain;
the agent's faithfulness read still stands).

**For a thorough audit, keep it from stopping early.** A real audit is multi-step (facts →
kernel audit → faithfulness/weakening → report). Two things help, and they pair: run the agent
in a high-effort, orchestrating mode (e.g. Claude Code's *ultracode*) so it fans out and
adversarially verifies each finding; and — since the agent can't do this itself — set a `/goal`
(`\goal` in Codex) whose condition is the full verdict + report, so it doesn't quit after the
cheap scan.

## What it found on a real "P = NP" preprint

Run against `TiruArt/Pedigree-Polytopes-Lean4` (arXiv:2606.03194, *"Lean 4
Machine-Verified Proof of P = NP"*):

- the brief lays it bare — the conclusion `P_equals_NP` unfolds to
  `def P_equals_NP : Prop := True`, alongside 15 custom axioms, 13 `sorry`s, and 7
  placeholder defs; an agent reading that calls it **`VACUOUS`**;
- kernel audit — `p_equals_np` depends on **six** project axioms
  (`cook_np_completeness`, `karp_stsp_np_complete`, `tardos_strongly_polynomial`,
  `maurras_separation`, `gls_optimisation`, `membership_An_of_Pn`) and no others: the
  entire mathematical content is *assumed*. "Zero sorries in the main chain" is
  technically true and beside the point.

See [`report/`](report/) for the full write-up and the example corpus in
[`examples/`](examples/).

### …and at scale

For a large repo or monorepo, scope the checker to a subtree (`--include`/`--exclude`) or run
it per headline theorem. We validate the protocol against big LLM-autoformalized corpora during
development; those per-folder reports reproduce third-party content and are **not bundled here**
— regenerate them after cloning the source with `scripts/vacuity_report.py`.

## Layout

```
vacuity/            the facts package (leanlex, tokens, aliasing, resolve, axioms,
                    findings, scan, headline, texsource, cli, report_tex) — no deps
scripts/            lean_axiom_probe.py (kernel audit), lean_facts.py + make_brief.py
                    (the facts brief), tex_lean_compare.py, vacuity_report.py (LaTeX)
skills/             lean-vacuity-check + lean-vacuity-redteam agent skills (SKILL.md)
commands/           Claude Code slash commands (/check-vacuity, /redteam-vacuity)
prompts/            Codex prompts (check-vacuity, redteam-vacuity)
examples/           labelled test corpus: vacuous/, genuine/, external/ (cloned)
tests/              pytest suite for the detectors
report/             the LaTeX report (report.tex); per-repo reports regenerate locally
templates/          reusable report LaTeX: \leanid/\filename macros, preamble, skeleton
.claude-plugin/ .codex-plugin/ .agents/   dual-publish manifests
```

## License

MIT — see [LICENSE](LICENSE).
