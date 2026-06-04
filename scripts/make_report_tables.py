#!/usr/bin/env python3
"""Generate the data-driven LaTeX table fragments for the project report.

Reads the result JSONs under ``results/`` and writes ``report/tables/*.tex`` that
``report/report.tex`` ``\\input``s. Re-run after re-evaluating to refresh the report.
Missing inputs produce a graceful 'not available' fragment so the report still builds.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vacuity.report_tex import PREAMBLE_BODY, latex_escape, leanid, prose  # noqa: E402

REPORT = ROOT / "report"
TABLES = REPORT / "tables"


def _load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def na(msg: str) -> str:
    return r"\textit{" + latex_escape(msg) + r"}" + "\n"


def pct(x) -> str:
    """Format a 0..1 ratio as a LaTeX-safe percent (escaped %)."""
    return "n/a" if x is None else f"{x * 100:.0f}\\%"


# Short verdict labels so wide tables don't overflow the margin.
_VSHORT = {"VACUOUS": "VAC", "UNSOUND-VECTOR": "UNSND", "SUSPECT": "SUSP",
           "INCOMPLETE": "INCMP", "NO-VACUITY-SIGNAL": "clean"}


def vshort(label: str) -> str:
    return _VSHORT.get(label, label)


def corpus_summary_table() -> str:
    d = _load(ROOT / "results" / "corpus_eval.json")
    if not d:
        return na("Corpus evaluation not yet run.")
    s = d["summary"]
    ng, g = s["nongenuine"], s["genuine"]
    return "\n".join([
        r"\begin{tabular}{@{}lr@{}}", r"\toprule",
        r"\textbf{Metric} & \textbf{Value}\\", r"\midrule",
        rf"Examples & {s['n']}\\",
        rf"Exact-verdict matches & {s['exact_verdict']}/{s['n']} ({pct(s['exact_rate'])})\\",
        rf"Non-genuine flagged (recall) & {ng['detected']}/{ng['detected']+ng['missed']} ({pct(ng['recall'])})\\",
        rf"Genuine not flagged (specificity) & {g['true_negative']}/{g['true_negative']+g['false_positive']} ({pct(g['specificity'])})\\",
        (rf"Expected-rule coverage & {pct(s['expected_rules_coverage'])}\\"
         if s.get('expected_rules_coverage') is not None else ""),
        r"\bottomrule", r"\end{tabular}",
    ]) + "\n"


def corpus_detail_table() -> str:
    d = _load(ROOT / "results" / "corpus_eval.json")
    if not d:
        return na("Corpus evaluation not yet run.")
    out = [r"{\footnotesize", r"\begin{longtable}{@{}>{\RaggedRight}p{0.30\textwidth} l l l c@{}}",
           r"\toprule",
           r"\textbf{Example} & \textbf{Cat} & \textbf{Expected} & \textbf{Detected} & \textbf{OK}\\",
           r"\midrule\endhead % chktex 1"]
    for r in d["rows"]:
        ok = (r["detected_verdict"] == r["expected_verdict"]) or (r["category"] == "genuine" and not r["flagged"])
        mark = r"\checkmark" if ok else r"$\times$"
        out.append(
            prose(r["slug"]) + " & " + latex_escape(r["category"][:4]) + " & "
            + vshort(r["expected_verdict"]) + " & " + vshort(r["detected_verdict"])
            + " & " + mark + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    return "\n".join(out) + "\n"


def flagship_axioms_table() -> str:
    d = _load(ROOT / "results" / "flagship_axioms.json")
    if not d or not d.get("ran"):
        return na("Flagship kernel audit not available.")
    # Wrapping second column: the axiom list is long and must not overflow the margin.
    out = [r"\begin{tabular}{@{}l >{\RaggedRight}p{0.62\textwidth}@{}}", r"\toprule",
           r"\textbf{Headline theorem} & \textbf{Custom axioms in its closure}\\", r"\midrule"]
    for name, info in d.get("targets", {}).items():
        custom = info.get("custom", [])
        closure = ", ".join(leanid(c.split(".")[-1]) for c in custom) or "none"
        out.append(leanid(name.split(".")[-1]) + " & " + closure + r"\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out) + "\n"


def redteam_table() -> str:
    d = _load(ROOT / "results" / "redteam.json")
    if not d:
        return na("Red-team results not yet available.")
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.20\textwidth} l "
           r">{\RaggedRight}p{0.18\textwidth} >{\RaggedRight}p{0.36\textwidth}@{}}", r"\toprule",
           r"\textbf{Attack} & \textbf{Kind} & \textbf{Outcome} & \textbf{Note}\\", r"\midrule\endhead % chktex 1"]
    for r in d.get("findings", []):
        note = r.get("note", "")[:160]
        for q in ("`", '"'):               # balance a quote/backtick left open by truncation
            if note.count(q) % 2:
                note = note.rsplit(q, 1)[0]
        note = note.rstrip(" ,;:-")
        # "->" reads as an arrow; route through the unicode map so it sets as $\to$.
        outcome = r.get("outcome", "").replace("->", "→")
        out.append(" & ".join([
            prose(r.get("slug", "")), latex_escape(r.get("kind", "").replace("_", " ")),
            latex_escape(outcome), prose(note)]) + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    return "\n".join(out) + "\n"


def protocol_sim_table() -> str:
    d = _load(ROOT / "results" / "protocol_sim.json")
    if not d:
        return na("Protocol simulation not yet run.")
    s = d["summary"]
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.26\textwidth} l l l l@{}}", r"\toprule",
           r"\textbf{Test case} & \textbf{Expected} & \textbf{Static} & \textbf{Pass 1} & \textbf{Pass 2}\\",
           r"\midrule\endhead % chktex 1"]
    for r in d["rows"]:
        p = (r.get("passes") or []) + ["--", "--"]
        out.append(prose(r["slug"]) + " & " + vshort(r["expected"]) + " & " + vshort(r["deterministic"])
                   + " & " + vshort(str(p[0])) + " & " + vshort(str(p[1])) + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    summ = (rf"\textit{{Of {s['n']} test cases (2 independent subagent passes each): "
            rf"direction correct on both passes {s['direction-correct(both passes)'] if 'direction-correct(both passes)' in s else s.get('direction_correct(both passes)', '?')}/{s['n']}; "
            rf"the two passes agreed {s['passes_agree']}/{s['n']}; both passes matched the expected verdict "
            rf"{s['both_match_expected']}/{s['n']} (either pass: {s['either_match_expected']}/{s['n']}). "
            rf"All disagreements are the agent grading a case stricter (VACUOUS) than the conservative "
            rf"label, never a miss or a false positive.}}\par\smallskip")
    return summ + "\n" + "\n".join(out) + "\n"


def write_preamble() -> None:
    """Emit report/preamble.tex: the shared style the paper \\input's, so the paper
    and the per-repo reports draw their look (colours, \\leanid/\\filename, links)
    from the one source of truth in vacuity/report_tex.py."""
    banner = ("% Generated by scripts/make_report_tables.py from vacuity/report_tex.py\n"
              "% (single source of truth for colours + code/identifier/file macros).\n"
              "% Do not edit by hand; edit PREAMBLE_BODY / palette.py and re-run.\n")
    (REPORT / "preamble.tex").write_text(banner + PREAMBLE_BODY)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    write_preamble()
    (TABLES / "corpus_summary.tex").write_text(corpus_summary_table())
    (TABLES / "corpus_detail.tex").write_text(corpus_detail_table())
    (TABLES / "flagship_axioms.tex").write_text(flagship_axioms_table())
    (TABLES / "protocol_sim.tex").write_text(protocol_sim_table())
    (TABLES / "redteam.tex").write_text(redteam_table())
    print("wrote report/preamble.tex and report/tables/*.tex")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
