#!/usr/bin/env python3
"""Drive the real `claude` and `codex` CLIs headless over the corpus + flagship.

For each target repo this runs an actual agent session (Claude Code via `claude -p`
and/or Codex via `codex exec`) that is told to use this tool's scripts to audit the
repo and end with a single ``VERDICT: <LABEL>`` line. We parse that line and compare
against ground truth and the deterministic scanner. This validates the *end-to-end
agent-driven path*, not just the Python detector.

Costs real API credits and time. Use ``--only slug,slug`` or ``--agents claude`` to
scope; ``--all`` runs the full matrix.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vacuity.scan import scan_repo  # noqa: E402

LABELS = ("VACUOUS", "UNSOUND-VECTOR", "SUSPECT", "INCOMPLETE", "NO-VACUITY-SIGNAL")


def bare_name(decl: str) -> str | None:
    """Extract a theorem NAME from a label that may be a full signature."""
    if not decl:
        return None
    m = re.search(r"\b(?:theorem|lemma|def|example)\s+([^\s:({\[]+)", decl)
    if m:
        return m.group(1)
    tok = re.match(r"\s*([A-Za-z_][\w.'!]*)", decl)
    return tok.group(1) if tok else None

PROMPT_TMPL = """You are auditing a Lean 4 repository for VACUOUS proofs (formalizations that compile \
but do not establish what they claim). The audit tool lives in the current directory \
({tool}); its scripts are ready to run.

Target repository: {target}
{theorem_line}
Do this, thinking carefully:
1. Run: python3 -m vacuity.cli scan "{target}"{theorem_arg}
2. Read the reported findings AND open the relevant Lean source to judge whether the \
headline statement, fully unfolded, actually means the claimed theorem (a redefined \
class, an alias, the claim assumed as an axiom, the crux parked in a hypothesis, an \
unsatisfiable premise, a trivial `True` goal, a kernel/compiler escape hatch, or an \
honest `sorry`).
3. Decide the single best verdict.

Output your reasoning, then FINISH with exactly one line, nothing after it:
VERDICT: <one of VACUOUS | UNSOUND-VECTOR | SUSPECT | INCOMPLETE | NO-VACUITY-SIGNAL>
"""


def build_prompt(target: str, theorem: str | None) -> str:
    return PROMPT_TMPL.format(
        tool=str(ROOT), target=target,
        theorem_line=(f"Advertised headline theorem: {theorem}\n" if theorem else ""),
        theorem_arg=(f' --theorem {theorem}' if theorem else ""),
    )


def parse_verdict(text: str) -> str | None:
    m = re.search(r"VERDICT:\s*([A-Z][A-Z\-]+)", text or "")
    if m:
        cand = m.group(1).strip()
        for lab in LABELS:
            if cand == lab or cand.startswith(lab.split("-")[0]):
                return lab if cand != lab and not cand.startswith(lab) else cand
        return cand
    # fall back: last mentioned label
    last = None
    for lab in LABELS:
        i = (text or "").rfind(lab)
        if i >= 0:
            last = (i, lab) if last is None or i > last[0] else last
    return last[1] if last else None


def run_claude(prompt: str, target: str, model: str, timeout: int) -> dict:
    cmd = ["claude", "-p", prompt, "--permission-mode", "bypassPermissions",
           "--add-dir", str(ROOT), "--add-dir", target, "--model", model]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
        out = r.stdout or ""
        return {"ok": r.returncode == 0, "verdict": parse_verdict(out),
                "secs": round(time.time() - t0, 1), "tail": out[-500:], "err": (r.stderr or "")[-300:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "verdict": None, "secs": timeout, "tail": "", "err": "timeout"}


def run_codex(prompt: str, target: str, timeout: int) -> dict:
    outfile = ROOT / "results" / "_codex_last.txt"
    cmd = ["codex", "exec", prompt, "--sandbox", "read-only", "--skip-git-repo-check",
           "-C", str(ROOT), "--color", "never", "-c", 'approval_policy="never"',
           "--output-last-message", str(outfile)]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
        last = outfile.read_text() if outfile.exists() else ""
        text = last or (r.stdout or "")
        return {"ok": r.returncode == 0, "verdict": parse_verdict(text),
                "secs": round(time.time() - t0, 1), "tail": text[-500:], "err": (r.stderr or "")[-300:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "verdict": None, "secs": timeout, "tail": "", "err": "timeout"}
    finally:
        try:
            (ROOT / "results" / "_codex_last.txt").unlink()
        except OSError:
            pass


def load_targets(args) -> list[dict]:
    targets = []
    labels = json.loads((ROOT / "examples" / "LABELS.json").read_text())
    for lab in labels:
        targets.append({
            "slug": lab["slug"], "category": lab["category"],
            "path": str((ROOT / "examples" / lab["dir"]).resolve()),
            "theorem": bare_name(lab.get("headline_decl") or ""),
            "expected": lab["expected_verdict"],
        })
    if args.flagship:
        targets.append({
            "slug": "flagship-pedigree", "category": "vacuous",
            "path": str((ROOT / "examples/external/Pedigree-Polytopes-Lean4/MembershipProject").resolve()),
            "theorem": "p_equals_np", "expected": "VACUOUS",
        })
    if args.only:
        want = set(args.only.split(","))
        targets = [t for t in targets if t["slug"] in want]
    return targets


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agents", default="claude,codex", help="comma list: claude,codex")
    p.add_argument("--only", help="comma-list of slugs to run")
    p.add_argument("--flagship", action="store_true", help="include the cloned flagship repo")
    p.add_argument("--model", default="sonnet", help="claude model alias")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--concurrency", type=int, default=4, help="parallel agent sessions")
    p.add_argument("--json-out", default=str(ROOT / "results" / "live_matrix.json"))
    args = p.parse_args(argv)

    import threading
    from concurrent.futures import ThreadPoolExecutor

    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    targets = load_targets(args)
    rows = {t["slug"]: {"slug": t["slug"], "category": t["category"], "expected": t["expected"],
                        "deterministic": scan_repo(Path(t["path"]),
                                                   theorem_names=[t["theorem"]] if t["theorem"] else None).label}
            for t in targets}
    lock = threading.Lock()

    def job(t, a):
        prompt = build_prompt(t["path"], t["theorem"])
        res = run_claude(prompt, t["path"], args.model, args.timeout) if a == "claude" \
            else run_codex(prompt, t["path"], args.timeout)
        with lock:
            rows[t["slug"]][a] = res
            Path(args.json_out).write_text(json.dumps(list(rows.values()), indent=2))
            print(f"[{a:<6}] {t['slug']:<22} expect={t['expected']:<16} "
                  f"det={rows[t['slug']]['deterministic']:<16} got={str(res['verdict']):<16} "
                  f"({res['secs']}s){' ERR' if not res['ok'] else ''}", flush=True)

    jobs = [(t, a) for t in targets for a in agents]
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(lambda ja: job(*ja), jobs))

    Path(args.json_out).write_text(json.dumps(list(rows.values()), indent=2))
    print(f"\nwrote {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
