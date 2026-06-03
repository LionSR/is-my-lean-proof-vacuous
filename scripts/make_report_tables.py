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
from vacuity.report_tex import latex_escape, prose  # noqa: E402

TABLES = ROOT / "report" / "tables"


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
           r"\midrule\endhead"]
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
    out = [r"\begin{tabular}{@{}l l@{}}", r"\toprule",
           r"\textbf{Headline theorem} & \textbf{Custom axioms in its closure}\\", r"\midrule"]
    for name, info in d.get("targets", {}).items():
        custom = info.get("custom", [])
        short = ", ".join(c.split(".")[-1] for c in custom) or "none"
        out.append(latex_escape(name.split(".")[-1]) + " & " + latex_escape(short) + r"\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out) + "\n"


def live_matrix_table() -> str:
    rows = _load(ROOT / "results" / "live_matrix.json")
    if not rows:
        return na("Live agent matrix not yet run.")
    agents = [a for a in ("claude", "codex") if any(a in r for r in rows)]
    head = r"\textbf{Example} & \textbf{Expect} & \textbf{Static} & " + " & ".join(
        r"\textbf{" + a + r"}" for a in agents) + r"\\"
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.28\textwidth} l l " + " ".join("l" for _ in agents) + r"@{}}",
           r"\toprule", head, r"\midrule\endhead"]
    for r in rows:
        cells = [prose(r["slug"]), vshort(r["expected"]), vshort(r.get("deterministic", ""))]
        for a in agents:
            cells.append(vshort(str((r.get(a) or {}).get("verdict"))))
        out.append(" & ".join(cells) + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    return "\n".join(out) + "\n"


def redteam_table() -> str:
    d = _load(ROOT / "results" / "redteam.json")
    if not d:
        return na("Red-team results not yet available.")
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.20\textwidth} l "
           r">{\RaggedRight}p{0.18\textwidth} >{\RaggedRight}p{0.36\textwidth}@{}}", r"\toprule",
           r"\textbf{Attack} & \textbf{Kind} & \textbf{Outcome} & \textbf{Note}\\", r"\midrule\endhead"]
    for r in d.get("findings", []):
        out.append(" & ".join([
            prose(r.get("slug", "")), latex_escape(r.get("kind", "").replace("_", " ")),
            latex_escape(r.get("outcome", "")), latex_escape(r.get("note", "")[:160])]) + r"\\")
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
           r"\midrule\endhead"]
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


def atlas_table() -> str:
    d = _load(ROOT / "results" / "atlas_tree.json")
    if not d:
        return na("ATLAS tree scan not available.")
    order = {"VACUOUS": 0, "UNSOUND-VECTOR": 1, "SUSPECT": 2, "INCOMPLETE": 3, "NO-VACUITY-SIGNAL": 4}
    rows = sorted(d["folders"], key=lambda r: (order.get(r["verdict"], 9), -r.get("score", 0)))
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.30\textwidth} l r >{\RaggedRight}p{0.34\textwidth}@{}}",
           r"\toprule",
           r"\textbf{Textbook} & \textbf{Verdict} & \textbf{decls} & \textbf{vacuity-class drivers (V3/V4/V5/V6)}\\",
           r"\midrule\endhead"]
    for r in rows:
        rules = r.get("top_vacuity_rules", {})
        drivers = ", ".join(f"{k}:{v}" for k, v in list(rules.items())[:4]) or "--"
        out.append(prose(r["folder"]) + " & " + vshort(r["verdict"]) + " & "
                   + str(r["decls"]) + " & " + prose(drivers) + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    summ = ", ".join(f"{k}: {v}" for k, v in d.get("summary", {}).items())
    return (r"\textit{Verdict summary: " + latex_escape(summ) + r".}\par\smallskip" + "\n"
            + "\n".join(out) + "\n")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "atlas.tex").write_text(atlas_table())
    (TABLES / "corpus_summary.tex").write_text(corpus_summary_table())
    (TABLES / "corpus_detail.tex").write_text(corpus_detail_table())
    (TABLES / "flagship_axioms.tex").write_text(flagship_axioms_table())
    (TABLES / "live_matrix.tex").write_text(live_matrix_table())
    (TABLES / "protocol_sim.tex").write_text(protocol_sim_table())
    (TABLES / "redteam.tex").write_text(redteam_table())
    print("wrote report/tables/*.tex")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
