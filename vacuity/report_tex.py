"""Render a vacuity verdict (static + kernel + faithfulness) into professional LaTeX.

Kept dependency-light: pdflatex with only widely-available packages (geometry,
xcolor, booktabs, longtable, hyperref, fancyhdr, enumitem). The same primitives
(`latex_escape`, `findings_table`, `verdict_banner`) are reused by the project's
own LaTeX report so detection and reporting code is not duplicated.
"""

from __future__ import annotations

import re

_SEV_COLOR = {
    "CRITICAL": "critRed",
    "HIGH": "highOrange",
    "MEDIUM": "medAmber",
    "LOW": "lowGray",
    "INFO": "infoGray",
}
_VERDICT_COLOR = {
    "VACUOUS": "critRed",
    "UNSOUND-VECTOR": "highOrange",
    "SUSPECT": "medAmber",
    "INCOMPLETE": "lowGray",
    "NO-VACUITY-SIGNAL": "okGreen",
}
_VERDICT_GLOSS = {
    "VACUOUS": "The artifact does not establish the claimed theorem.",
    "UNSOUND-VECTOR": "The proof compiles only via a soundness escape hatch.",
    "SUSPECT": "Strong vacuity tripwires fired; the statement needs human review.",
    "INCOMPLETE": "Honestly unfinished (sorry/admit); not yet a proof.",
    "NO-VACUITY-SIGNAL": "No vacuity signal from the static layers (not a faithfulness guarantee).",
}

PREAMBLE = r"""\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\usepackage{parskip}
\definecolor{critRed}{HTML}{B00020}
\definecolor{highOrange}{HTML}{C8500A}
\definecolor{medAmber}{HTML}{9A7B00}
\definecolor{lowGray}{HTML}{555555}
\definecolor{infoGray}{HTML}{777777}
\definecolor{okGreen}{HTML}{1B7F3B}
\definecolor{panelbg}{HTML}{F4F4F6}
\newcommand{\code}[1]{\texttt{\small #1}}
\pagestyle{fancy}\fancyhf{}
\rhead{\small Lean vacuity report}\lhead{\small\leftmark}
\cfoot{\thepage}
\setlength{\headheight}{14pt}
"""


def latex_escape(s: str) -> str:
    if s is None:
        return ""
    # Collapse all whitespace (incl. newlines) to single spaces — an evidence snippet
    # with an embedded blank line would otherwise end a paragraph inside \texttt{...}.
    s = re.sub(r"\s+", " ", str(s)).strip()
    repl = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    # Replace backslash first to avoid double-escaping introduced sequences.
    out = []
    for ch in s:
        out.append(repl.get(ch, ch))
    text = "".join(out)
    # Common unicode → safe pdflatex text.
    for u, t in {
        "→": r"$\to$", "↦": r"$\mapsto$", "↔": r"$\leftrightarrow$", "⇒": r"$\Rightarrow$",
        "∀": r"$\forall$", "∃": r"$\exists$", "¬": r"$\neg$",
        "≤": r"$\leq$", "≥": r"$\geq$", "≠": r"$\neq$", "≈": r"$\approx$", "≡": r"$\equiv$",
        "∈": r"$\in$", "∉": r"$\notin$", "∋": r"$\ni$", "⊆": r"$\subseteq$", "⊂": r"$\subset$",
        "∧": r"$\wedge$", "∨": r"$\vee$", "⊤": r"$\top$", "⊥": r"$\bot$", "∅": r"$\emptyset$",
        "∑": r"$\sum$", "∏": r"$\prod$", "∪": r"$\cup$", "∩": r"$\cap$", "×": r"$\times$",
        "√": r"$\sqrt{}$", "∞": r"$\infty$", "∘": r"$\circ$", "∂": r"$\partial$", "∇": r"$\nabla$",
        "⟨": r"$\langle$", "⟩": r"$\rangle$", "⦃": r"$\{\!\{$", "⦄": r"$\}\!\}$",
        "ℕ": r"$\mathbb{N}$", "ℝ": r"$\mathbb{R}$", "ℚ": r"$\mathbb{Q}$", "ℂ": r"$\mathbb{C}$",
        "ℤ": r"$\mathbb{Z}$", "𝔽": r"$\mathbb{F}$",
        "α": r"$\alpha$", "β": r"$\beta$", "γ": r"$\gamma$", "δ": r"$\delta$", "ε": r"$\varepsilon$",
        "ζ": r"$\zeta$", "η": r"$\eta$", "θ": r"$\theta$", "κ": r"$\kappa$", "λ": r"$\lambda$",
        "μ": r"$\mu$", "ν": r"$\nu$", "π": r"$\pi$", "ρ": r"$\rho$", "σ": r"$\sigma$",
        "τ": r"$\tau$", "φ": r"$\varphi$", "χ": r"$\chi$", "ψ": r"$\psi$", "ω": r"$\omega$", "Δ": r"$\Delta$",
        "✖": "x", "▲": "!", "●": "*", "·": r"$\cdot$", "—": "---", "–": "--", "…": r"\ldots{}",
        "₀": r"$_0$", "₁": r"$_1$", "₂": r"$_2$", "₃": r"$_3$", "₄": r"$_4$", "ₙ": r"$_n$",
        "ₖ": r"$_k$", "ᵢ": r"$_i$", "ⱼ": r"$_j$", "*": "*", "“": "``", "”": "''", "’": "'", "‘": "`",
    }.items():
        text = text.replace(u, t)
    # Drop any remaining non-ASCII so pdflatex never hits an unknown glyph.
    text = "".join(ch if ord(ch) < 128 else "" for ch in text)
    return text


def verdict_banner(label: str, headline: str) -> str:
    color = _VERDICT_COLOR.get(label, "lowGray")
    return (
        r"\noindent\colorbox{" + color + r"!12}{%" + "\n"
        r"\parbox{\dimexpr\textwidth-2\fboxsep}{\vspace{2pt}" + "\n"
        r"{\large\bfseries\color{" + color + r"} VERDICT: " + latex_escape(label) + r"}\\[2pt]" + "\n"
        + latex_escape(headline) + r"\vspace{3pt}}}" + "\n\n"
        r"\smallskip\noindent\textit{" + latex_escape(_VERDICT_GLOSS.get(label, "")) + r"}\par" + "\n"
    )


def findings_table(findings: list[dict], *, limit: int | None = None) -> str:
    rows = findings if limit is None else findings[:limit]
    if not rows:
        return r"\textit{No findings at or above the reporting threshold.}" + "\n"
    out = [
        r"\begin{longtable}{@{}l l l p{0.46\textwidth}@{}}",
        r"\toprule",
        r"\textbf{Sev} & \textbf{Rule} & \textbf{Location} & \textbf{Finding}\\",
        r"\midrule\endhead",
    ]
    for f in rows:
        sev = f.get("severity_label", "")
        color = _SEV_COLOR.get(sev, "lowGray")
        loc = f.get("file", "")
        if f.get("line"):
            loc += f":{f['line']}"
        out.append(
            r"{\color{" + color + r"}\textbf{" + latex_escape(sev[:4]) + r"}} & "
            + r"\code{" + latex_escape(f.get("rule", "")) + r"} & "
            + r"\code{" + latex_escape(loc) + r"} & "
            + latex_escape(f.get("title", "")) + r"\\"
        )
    out += [r"\bottomrule", r"\end{longtable}"]
    return "\n".join(out) + "\n"


def _detail_block(findings: list[dict], *, severities=("CRITICAL", "HIGH")) -> str:
    sel = [f for f in findings if f.get("severity_label") in severities]
    if not sel:
        return ""
    out = [r"\subsection*{Detailed high-severity findings}", r"\begin{itemize}[leftmargin=1.2em]"]
    for f in sel:
        color = _SEV_COLOR.get(f.get("severity_label", ""), "lowGray")
        loc = f.get("file", "")
        if f.get("line"):
            loc += f":{f['line']}"
        out.append(r"\item {\color{" + color + r"}\textbf{[" + latex_escape(f.get("severity_label", "")) +
                   r"] " + latex_escape(f.get("rule", "")) + r"}} \code{" + latex_escape(loc) + r"}\\")
        out.append(latex_escape(f.get("title", "")) + r"\\")
        out.append(r"{\small " + latex_escape(f.get("detail", "")) + r"}")
        if f.get("evidence"):
            out.append(r"\\{\small\textit{evidence:} \code{" + latex_escape(f.get("evidence", "")) + r"}}")
        if f.get("suggestion"):
            out.append(r"\\{\small$\hookrightarrow$ " + latex_escape(f.get("suggestion", "")) + r"}")
    out.append(r"\end{itemize}")
    return "\n".join(out) + "\n"


def _axiom_section(audit: dict | None) -> str:
    if not audit:
        return r"\textit{Kernel axiom audit was not run (static layers only).}" + "\n"
    if not audit.get("ran"):
        return (r"\textit{Kernel axiom audit did not run: " +
                latex_escape((audit.get("error") or "")[:400]) + r"}" + "\n")
    out = [r"\begin{longtable}{@{}l l p{0.5\textwidth}@{}}", r"\toprule",
           r"\textbf{Theorem} & \textbf{Status} & \textbf{Axiom closure}\\", r"\midrule\endhead"]
    for name, info in audit.get("targets", {}).items():
        if info.get("sorry"):
            status = r"{\color{critRed}\textbf{sorryAx}}"
        elif info.get("custom"):
            status = r"{\color{critRed}\textbf{custom}}"
        elif info.get("compiler_trust"):
            status = r"{\color{highOrange}\textbf{compiler}}"
        else:
            status = r"{\color{okGreen}\textbf{clean}}"
        out.append(r"\code{" + latex_escape(name) + r"} & " + status + r" & \code{" +
                   latex_escape(", ".join(info.get("axioms", [])) or "none") + r"}\\")
    out += [r"\bottomrule", r"\end{longtable}"]
    return "\n".join(out) + "\n"


def _faithfulness_section(faith: list[dict] | None) -> str:
    if not faith:
        return (r"\textit{No Layer-2 faithfulness findings were supplied. Faithfulness of the "
                r"statement to the intended claim is therefore \textbf{unverified}.}" + "\n")
    out = [r"\begin{itemize}[leftmargin=1.2em]"]
    for f in faith:
        sev = f.get("severity", "MEDIUM").upper()
        color = _SEV_COLOR.get(sev, "medAmber")
        out.append(r"\item {\color{" + color + r"}\textbf{[" + latex_escape(sev) + r"]}} "
                   + r"\code{" + latex_escape(f.get("term", f.get("decl", ""))) + r"} --- "
                   + latex_escape(f.get("finding", "")))
        if f.get("evidence"):
            out.append(r"\\{\small\textit{evidence:} " + latex_escape(f.get("evidence", "")) + r"}")
    out.append(r"\end{itemize}")
    return "\n".join(out) + "\n"


_CAT_PHRASE = {
    "incompleteness": "unfinished proofs (`sorry`/`admit`)",
    "unsoundness": "soundness escape hatches (custom axioms / `native_decide` / `unsafe` / kernel bypass)",
    "triviality": "logically trivial or vacuously-true statements",
    "aliasing": "key terms defined to make the claim hold (trivial/aliased/opaque definitions)",
    "assumed-goal": "the crux assumed as a hypothesis (bridge / conclusion-shaped premises)",
    "faithfulness": "statements that may not mean the intended claim",
    "hygiene": "option toggles / build-posture notes",
}


def _cite(findings, rules, n=3):
    sel = [f for f in findings if f.get("rule") in rules]
    out = []
    for f in sel[:n]:
        loc = f.get("file", "")
        if f.get("line"):
            loc += f":{f['line']}"
        out.append(r"\code{" + latex_escape(f.get("decl") or f.get("rule")) + r"} (" + latex_escape(loc) + ")")
    extra = f" and {len(sel) - n} more" if len(sel) > n else ""
    return ", ".join(out) + (latex_escape(extra) if extra else "")


def _assessment(v: dict, axiom_audit: dict | None) -> str:
    from collections import Counter
    findings = v.get("findings", [])
    label = v.get("label", "")
    rule_n = Counter(f["rule"] for f in findings)
    cats = Counter(f["category"] for f in findings)
    sorry_n = rule_n.get("V1-sorry", 0) + rule_n.get("V1-admit", 0)
    lines: list[str] = []

    # 1. the headline rationale, verdict-specific, citing the actual drivers
    if label == "VACUOUS":
        crit_rules = {"V3-trivial-concl", "V3-refl-concl", "V3-tautology-concl", "V3-false-hyp",
                      "V4-trivial-def", "V4-alias", "V4-alias-indirect", "V5-exact-hyp",
                      "V5-content-in-hyps", "V5-assumed-thesis", "AX-sorry"}
        lines.append(r"This artifact is judged \textbf{VACUOUS}: a headline declaration is logically "
                     r"trivial or assumes its own conclusion. The decisive evidence is "
                     + (_cite(findings, crit_rules) or "the critical findings below") + r".")
    elif label == "UNSOUND-VECTOR":
        un_rules = {"V2-axiom", "V2-native_decide", "V2-unsafe", "V2-unsafeCast", "V2-lcProof",
                    "V2-class-laundering", "V2-ofReduceBool", "AX-custom", "AX-compiler",
                    "V-opt-debug.skipKernelTC"}
        lines.append(r"This artifact is judged \textbf{UNSOUND-VECTOR}: it compiles only via a "
                     r"soundness escape hatch, so the kernel never independently verified the claim. "
                     r"The escape hatch(es): " + (_cite(findings, un_rules) or "see below") + r".")
    elif label == "SUSPECT":
        lines.append(r"This artifact is judged \textbf{SUSPECT}: strong heuristic tripwires fired and a "
                     r"human must inspect the headline statement before trusting it. See the high-severity "
                     r"findings below.")
    elif label == "INCOMPLETE":
        lines.append(rf"This artifact is judged \textbf{{INCOMPLETE}}: it contains {sorry_n} "
                     r"\code{sorry}/\code{admit} placeholder(s) --- honestly unfinished proofs, not a "
                     r"disguised non-proof. It is not yet a proof of its claims, but shows no sign of "
                     r"fraud. (The kernel axiom audit would confirm which headline theorems carry "
                     r"`sorryAx` in their closure.)")
    else:
        lines.append(r"\textbf{No vacuity signal} was found by the static layers. This is \emph{not} a "
                     r"certificate of faithfulness: it means the tripwires did not fire, not that the "
                     r"statement provably means the intended theorem.")

    # 2. what else was surfaced (category breakdown)
    other = [c for c in cats if c not in ("hygiene",)]
    if other:
        bits = []
        for c in sorted(other, key=lambda c: -cats[c]):
            if c == "incompleteness" and label == "INCOMPLETE":
                continue
            bits.append(f"{cats[c]} finding(s) of {_CAT_PHRASE.get(c, c)}")
        if bits:
            lines.append(r"\par\smallskip The scan also surfaced: " + latex_escape("; ".join(bits)) + r". "
                         r"Heuristic (\code{V5-*}, tautology) findings are review tripwires, not proofs of fraud.")

    # 3. what was checked / what was not
    checks = []
    checks.append("static layers (tokens, aliasing, triviality, bridges) ran")
    if axiom_audit and axiom_audit.get("ran"):
        checks.append("the kernel `#print axioms` audit ran")
    else:
        checks.append("the kernel `#print axioms` audit did \\emph{not} run (static-only)")
    lines.append(r"\par\smallskip \textit{Scope: " + latex_escape("; ".join(checks))
                 + r". Faithfulness of the statement to the intended claim is addressed in the "
                 r"Layer-2 review below.}")
    return "\n".join(lines) + "\n"


def render_repo_report(
    repo_name: str,
    verdict: dict,
    *,
    axiom_audit: dict | None = None,
    faithfulness=None,
    generated_on: str = "",
) -> str:
    counts = verdict.get("counts", {})
    counts_str = ", ".join(f"{k}={v}" for k, v in counts.items() if v)
    hl = ", ".join(verdict.get("headline_decls", [])) or "(none auto-detected)"
    # faithfulness may be a bare list of findings, or {review: "...", findings: [...]}
    review_prose, faith_findings = "", faithfulness
    if isinstance(faithfulness, dict):
        review_prose = faithfulness.get("review", "")
        faith_findings = faithfulness.get("findings", [])
    body = [
        PREAMBLE,
        r"\begin{document}",
        r"\begin{center}{\LARGE\bfseries Lean Proof Vacuity Report}\\[4pt]"
        + r"{\large \code{" + latex_escape(repo_name) + r"}}\\[2pt]"
        + (r"{\small Generated " + latex_escape(generated_on) + r"}" if generated_on else "")
        + r"\end{center}\vspace{6pt}",
        verdict_banner(verdict.get("label", ""), verdict.get("headline", "")),
        r"\section*{At a glance}",
        r"\begin{itemize}[leftmargin=1.2em,nosep]",
        r"\item \textbf{Headline theorem(s):} \code{" + latex_escape(hl) + r"}",
        r"\item \textbf{Scanned:} " + latex_escape(str(verdict.get("scanned_files", 0))) +
        r" file(s), " + latex_escape(str(verdict.get("scanned_decls", 0))) + r" declaration(s)",
        r"\item \textbf{Findings:} " + latex_escape(counts_str or "none"),
        r"\end{itemize}",
        r"\section{Why this verdict}",
        _assessment(verdict, axiom_audit),
        r"\section{Findings}",
        findings_table(verdict.get("findings", [])),
        _detail_block(verdict.get("findings", [])),
        r"\section{Kernel axiom audit}",
        r"The transitive axiom closure of each headline theorem, from Lean's "
        r"\code{\#print axioms}. Sound closures use only \code{propext}, "
        r"\code{Classical.choice}, \code{Quot.sound}.",
        _axiom_section(axiom_audit),
        r"\section{Faithfulness review (Layer 2)}",
        r"Whether the statement, fully unfolded, expresses the intended claim. A clean "
        r"build never establishes this --- it must be checked by reading the definitions.",
        (r"\par\smallskip\noindent " + latex_escape(review_prose) + r"\par\smallskip"
         if review_prose else ""),
        _faithfulness_section(faith_findings),
        r"\section{Limitations}",
        r"\begin{itemize}[leftmargin=1.2em]",
        r"\item The static layer is a set of conservative \emph{tripwires}; heuristic "
        r"findings (\code{V5-*}) flag patterns for review, not proven fraud.",
        r"\item A clean Layer-1 result plus a clean axiom audit certifies the artifact is "
        r"sound and complete \emph{for the stated theorem} --- it says nothing about whether "
        r"that theorem is the intended one.",
        r"\item Absence of findings is not a proof of correctness.",
        r"\end{itemize}",
    ]
    for n in verdict.get("notes", []):
        body.append(r"\par\smallskip\noindent\textit{Note: " + latex_escape(n) + r"}")
    body.append(r"\end{document}")
    return "\n".join(body) + "\n"
