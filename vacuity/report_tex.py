"""Render a vacuity verdict (static + kernel + faithfulness) into professional LaTeX.

Kept dependency-light: pdflatex with only widely-available packages (geometry,
xcolor, booktabs, longtable, hyperref, fancyhdr, enumitem). The same primitives
(`latex_escape`, `findings_table`, `verdict_banner`) are reused by the project's
own LaTeX report so detection and reporting code is not duplicated.
"""

from __future__ import annotations

import re

from .palette import SEVERITY, conf_tex, confidence_band, latex_color_defs, sev_tex

# Severity / verdict colours both derive from the single palette (no duplicate maps).
_SEV_COLOR = {label: name for label, (_hex, name, _g) in SEVERITY.items()}
_VERDICT_COLOR = {
    "VACUOUS": sev_tex("CRITICAL"),
    "UNSOUND-VECTOR": sev_tex("HIGH"),
    "SUSPECT": sev_tex("MEDIUM"),
    "INCOMPLETE": sev_tex("LOW"),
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
\usepackage{array}
\usepackage{ragged2e}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\usepackage{parskip}
""" + latex_color_defs() + r"""
\newcommand{\code}[1]{\texttt{\small #1}}
\newcommand{\conftag}[2]{{\footnotesize\color{#1}[#2]}}
% wrap long paths / identifiers gracefully instead of overflowing the margin
\sloppy
\setlength{\emergencystretch}{3em}
\pagestyle{fancy}\fancyhf{}
\rhead{\small Lean vacuity report}\lhead{\small\leftmark}
\cfoot{\thepage}
\setlength{\headheight}{14pt}
"""

# Plain-English explanation of each rule family — shown so a non-specialist
# understands *what the issue means*, not just its terse id.
RULE_EXPLAIN = {
    "V1-sorry": "An unfinished proof: `sorry` is a placeholder Lean accepts but does not prove.",
    "V1-admit": "An unfinished proof: `admit` closes a goal without proving it.",
    "AX-sorry": "The kernel confirms a `sorry` is in this theorem's proof — it is genuinely not proved.",
    "V2-axiom": "A custom `axiom` asserts something as true with no proof; the result is assumed, not derived.",
    "AX-custom": "The kernel used a project-declared axiom to accept this theorem — the content is assumed.",
    "V2-native_decide": "`native_decide` trusts compiled code instead of the kernel; a wrong instance could prove a falsehood.",
    "AX-compiler": "The proof trusts the compiler (native_decide), not the kernel.",
    "V2-class-laundering": "The hard fact is hidden in a typeclass field and pulled in via an instance argument never actually built — an axiom in disguise.",
    "V2-unsafe": "`unsafe`/low-level casts bypass the type system and cannot soundly back a proof.",
    "V-opt-debug.skipKernelTC": "The kernel type-checker is switched off, so the kernel never actually verified the proof.",
    "V-opt-autoImplicit": "With autoImplicit on, an undefined name silently becomes a variable, which can change what the statement says.",
    "V6-autoimplicit-undef": "The statement names things that are defined nowhere; under autoImplicit they are silent variables, so it asserts nothing about the real objects.",
    "V3-trivial-concl": "The goal reduces to `True` — it holds no matter what, so proving it establishes nothing.",
    "V3-refl-concl": "The goal is `x = x`, true by reflexivity; it says nothing.",
    "V3-tautology-concl": "The goal is provably true without using any hypothesis (a tautology dressed up as a result).",
    "V3-false-hyp": "A premise can never hold, so the implication is *vacuously* true and proves nothing about reality.",
    "V4-trivial-def": "A key term is defined as everything/nothing (`True`/`univ`/`False`), so statements about it are trivial.",
    "V4-alias": "Two terms are defined to be the same thing, so any claim relating them holds by `rfl`.",
    "V4-alias-indirect": "Two terms reduce to the same definition after unfolding — a hidden alias (or duplicate).",
    "V4-opaque": "A term is `opaque`, so the kernel cannot unfold it; statements about it may be impossible to refute.",
    "V5-exact-hyp": "The proof just returns a hypothesis whose type is the goal — it assumes its own conclusion.",
    "V5-assumed-thesis": "A hypothesis is (a paraphrase of) the conclusion: the theorem assumes what it should prove.",
    "V5-assumed-direction": "The hard implication is taken as a hypothesis and merely applied; the difficult direction is assumed.",
    "V5-bridge-named": "A hypothesis named like a crux/oracle carries the real content as an assumption.",
    "V5-content-in-hyps": "The conclusion is trivial while the real content sits in assumed premises — content parked in the hypotheses.",
    "V6-extra-hyp": "The formal statement carries a hypothesis the source statement does not — a candidate extra premise that weakens the claim.",
}


def _conf_tag(confidence) -> str:
    """A small coloured confidence tag, e.g. {\\color{confHigh}[conf: high]}."""
    band = confidence_band(confidence)
    return r"\conftag{" + conf_tex(band) + r"}{conf: " + band + r"}"


def _breakable(esc: str) -> str:
    """Insert break points so long identifiers/paths wrap (runs on *escaped* text).

    Breaks after separators and at camelCase humps. Safe against the escaped LaTeX
    commands latex_escape emits (``\\textbackslash``, ``$\\mathbb{N}$`` …) because none
    contains a lower-then-upper boundary or a bare separator inside the command name.
    """
    for sep in (r"\_", "/", ".", ":", ","):
        esc = esc.replace(sep, sep + r"\allowbreak{}")
    # break hyphens *between alphanumerics* (rule ids like V5-assumed-direction) but
    # not the `---` em-dash ligature, then at camelCase humps.
    esc = re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", r"-\\allowbreak{}", esc)
    return re.sub(r"(?<=[a-z])(?=[A-Z])", r"\\allowbreak{}", esc)


def code(raw: str) -> str:
    """Escaped, *breakable* monospace — long paths/identifiers wrap at separators."""
    return r"\code{" + _breakable(latex_escape(raw)) + r"}"


def prose(raw: str) -> str:
    """Escaped prose that still wraps long snake_case / dotted identifiers."""
    return _breakable(latex_escape(raw))


def rule_explanation(rule: str) -> str:
    """Plain-English meaning of a rule id (longest known prefix match)."""
    if rule in RULE_EXPLAIN:
        return RULE_EXPLAIN[rule]
    for key, text in RULE_EXPLAIN.items():
        if rule.startswith(key.split("-")[0] + "-"):
            return text
    return ""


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


def _loc(f: dict) -> str:
    loc = f.get("file", "")
    if f.get("line"):
        loc += f":{f['line']}"
    return loc


def findings_table(findings: list[dict], *, limit: int | None = 60) -> str:
    rows = findings if (limit is None or len(findings) <= limit) else findings[:limit]
    omitted = 0 if (limit is None or len(findings) <= limit) else len(findings) - limit
    if not rows:
        return r"\textit{No findings at or above the reporting threshold.}" + "\n"
    # Fixed wrapping columns (sum < \textwidth) at footnotesize so nothing overflows.
    out = [
        r"\renewcommand{\arraystretch}{1.2}",
        r"{\footnotesize",
        r"\begin{longtable}{@{}l >{\RaggedRight}p{0.16\textwidth} "
        r">{\RaggedRight}p{0.26\textwidth} >{\RaggedRight}p{0.40\textwidth}@{}}",
        r"\toprule",
        r"\textbf{Sev} & \textbf{Rule} & \textbf{Location} & \textbf{Finding}\\",
        r"\midrule\endhead",
    ]
    for f in rows:
        sev = f.get("severity_label", "")
        color = _SEV_COLOR.get(sev, "lowGray")
        out.append(
            r"{\color{" + color + r"}\textbf{" + latex_escape(sev[:4]) + r"}} & "
            + code(f.get("rule", "")) + r" & "
            + code(_loc(f)) + r" & "
            + prose(f.get("title", "")) + r"\\"
        )
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
    if omitted:
        out.append(r"\textit{\small (\,+" + str(omitted) + r" further findings of lower or equal "
                   r"severity omitted from this table; all are in the JSON.)}")
    return "\n".join(out) + "\n"


def _detail_block(findings: list[dict], *, severities=("CRITICAL", "HIGH"), limit: int = 25) -> str:
    sel = [f for f in findings if f.get("severity_label") in severities]
    if not sel:
        return ""
    # Show at most ``limit`` (so a folder with hundreds of identical `sorry`s does not
    # produce a 60-page report); note how many of each rule were omitted.
    from collections import Counter
    shown, rest = sel[:limit], sel[limit:]
    out = [r"\subsection*{Detailed high-severity findings}"]
    if rest:
        omitted = Counter(f.get("rule", "") for f in rest)
        out.append(r"\textit{\small Showing the " + str(len(shown)) + r" highest-severity of "
                   + str(len(sel)) + r"; omitted: "
                   + latex_escape(", ".join(f"{n}x {r}" for r, n in omitted.most_common(8))) + r".}")
    out.append(r"\begin{itemize}[leftmargin=1.2em]")
    for f in shown:
        color = _SEV_COLOR.get(f.get("severity_label", ""), "lowGray")
        out.append(r"\item {\color{" + color + r"}\textbf{[" + latex_escape(f.get("severity_label", "")) +
                   r"] " + latex_escape(f.get("rule", "")) + r"}} " + _conf_tag(f.get("confidence")) +
                   r"~ " + code(_loc(f)) + r"\\")
        out.append(r"\textbf{" + prose(f.get("title", "")) + r"}\\")
        explain = rule_explanation(f.get("rule", ""))
        if explain:
            out.append(r"{\small\itshape What this means: " + prose(explain) + r"}\\")
        out.append(r"{\small " + prose(f.get("detail", "")) + r"}")
        if f.get("evidence"):
            out.append(r"\\{\small\textit{evidence:} " + code(f.get("evidence", "")) + r"}")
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
    out = [r"{\footnotesize",
           r"\begin{longtable}{@{}>{\RaggedRight}p{0.30\textwidth} l "
           r">{\RaggedRight}p{0.48\textwidth}@{}}", r"\toprule",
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
        out.append(code(name) + r" & " + status + r" & "
                   + code(", ".join(info.get("axioms", [])) or "none") + r"\\")
    out += [r"\bottomrule", r"\end{longtable}", r"}"]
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
                   + code(f.get("term", f.get("decl", ""))) + r" --- "
                   + prose(f.get("finding", "")))
        if f.get("evidence"):
            out.append(r"\\{\small\textit{evidence:} " + prose(f.get("evidence", "")) + r"}")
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
    hl_list = verdict.get("headline_decls", [])
    hl_extra = max(0, len(hl_list) - 15)
    hl = ", ".join(hl_list[:15]) or "(none auto-detected)"
    if hl_extra:
        hl += f", … (+{hl_extra} more)"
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
        r"\item \textbf{Headline theorem(s):} " + code(hl),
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
        (r"\par\smallskip\noindent " + prose(review_prose) + r"\par\smallskip"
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
