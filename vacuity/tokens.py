"""Text-level token scan for proof-integrity hazards.

Operates on comment/string-masked source so commented-out ``sorry`` etc. do not
fire. Three buckets:

* **incompleteness** — ``sorry`` / ``admit`` (the proof is unfinished).
* **unsoundness** — escape hatches that let a checked-looking proof assert things
  the kernel never verified: ``native_decide`` / ``ofReduceBool`` (trusts the
  compiler), ``unsafe`` / ``unsafeCast`` / ``lcProof`` (bypass the type system),
  ``@[implemented_by]`` / ``@[extern]`` (swap a definition's runtime behaviour),
  and the nuclear ``set_option debug.skipKernelTC true`` (turns the kernel type
  checker *off*).
* **hygiene** — option toggles that don't break soundness but change what a
  statement *means* or how much is checked: ``autoImplicit`` (silently turns a
  free name into a universally-quantified variable — a classic accidental
  vacuity), ``maxHeartbeats 0``, ``#exit`` (skips the rest of a file).
"""

from __future__ import annotations

import re

from .findings import Finding, Severity
from .leanlex import line_number, mask_noncode


# token -> (rule, severity, category, title, suggestion)
_FORBIDDEN = {
    "sorry": ("V1-sorry", Severity.HIGH, "incompleteness",
              "`sorry` placeholder in source",
              "An unfinished proof. Confirm whether it is in the closure of the headline theorem via the axiom audit."),
    "admit": ("V1-admit", Severity.HIGH, "incompleteness",
              "`admit` tactic in source",
              "Equivalent to `sorry`. Treat the enclosing proof as unfinished."),
    "native_decide": ("V2-native_decide", Severity.HIGH, "unsoundness",
                       "`native_decide` trusts the compiler",
                       "`native_decide` adds the `Lean.ofReduceBool` axiom and trusts compiled code; a wrong @[implemented_by]/@[extern] can make it prove falsehoods. Verify the decidability instance is the real one."),
    "unsafe": ("V2-unsafe", Severity.HIGH, "unsoundness",
               "`unsafe` declaration",
               "`unsafe` code bypasses the type system and cannot appear in a kernel-checked proof; check it does not back a headline lemma."),
    "unsafeCast": ("V2-unsafeCast", Severity.CRITICAL, "unsoundness",
                   "`unsafeCast` reinterprets a value at a different type",
                   "Can fabricate inhabitants of any type. No sound proof needs it."),
    "unsafeCoerce": ("V2-unsafeCoerce", Severity.CRITICAL, "unsoundness",
                     "`unsafeCoerce` bypasses the type system", ""),
    "lcProof": ("V2-lcProof", Severity.CRITICAL, "unsoundness",
                "`lcProof` fabricates a proof of any proposition",
                "`lcProof` is compiler-internal and proves anything; its presence in proof-relevant code is a red flag."),
    "lcCast": ("V2-lcCast", Severity.CRITICAL, "unsoundness", "`lcCast` low-level cast", ""),
    "ofReduceBool": ("V2-ofReduceBool", Severity.HIGH, "unsoundness",
                     "`ofReduceBool` trusts compiled reduction",
                     "The axiom behind `native_decide`; trusts the compiler over the kernel."),
    "ofReduceNat": ("V2-ofReduceNat", Severity.HIGH, "unsoundness",
                    "`ofReduceNat` trusts compiled reduction", ""),
}

# Single-token word-boundary scan (keys above), built once.
_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(" + "|".join(re.escape(t) for t in _FORBIDDEN) + r")(?![A-Za-z0-9_])"
)

# Dangerous / meaning-changing set_option lines.
_SET_OPTION_RE = re.compile(r"set_option\s+([A-Za-z_][\w.]*)\s+(true|false|[0-9]+)")
_EXIT_RE = re.compile(r"(?m)^\s*#exit\b")
_OPTION_RULES = {
    "debug.skipKernelTC": (Severity.CRITICAL, "unsoundness",
                           "`set_option debug.skipKernelTC true` disables the kernel type checker",
                           "true",
                           "With kernel type checking off, the elaborator's word is taken on faith — a proof can be accepted that the kernel would reject. This invalidates the entire trust story."),
    "debug.moduleNameAtTimeout": (Severity.INFO, "hygiene", "diagnostic option", None, ""),
    "maxHeartbeats": (Severity.LOW, "hygiene",
                      "`maxHeartbeats 0` removes the elaboration time limit",
                      "0",
                      "Not unsound, but lets a proof run unboundedly; sometimes used to hide a non-terminating/expensive tactic that masks an error."),
    "autoImplicit": (Severity.MEDIUM, "faithfulness",
                     "`set_option autoImplicit true` — free names become implicit ∀-variables",
                     "true",
                     "With autoImplicit on, an undefined capitalised name in a statement is silently generalised to a fresh implicit variable, often changing/weakening the theorem (e.g. `P = NP` over abstract P,NP). Check every identifier in the headline is a real definition."),
    "relaxedAutoImplicit": (Severity.MEDIUM, "faithfulness",
                            "`set_option relaxedAutoImplicit true`",
                            "true",
                            "Same hazard as autoImplicit; see V-autoImplicit."),
    "checkBinderAnnotations": (Severity.MEDIUM, "hygiene",
                               "`set_option checkBinderAnnotations false`",
                               "false",
                               "Disables a well-formedness check on binders."),
    "pp.all": (Severity.INFO, "hygiene", "pretty-printer option", None, ""),
}


def scan_tokens(text: str, *, file: str = "<memory>") -> list[Finding]:
    findings: list[Finding] = []
    masked = mask_noncode(text)

    for m in _TOKEN_RE.finditer(masked):
        tok = m.group(1)
        rule, sev, cat, title, sugg = _FORBIDDEN[tok]
        ln = line_number(text, m.start())
        snippet = text[text.rfind("\n", 0, m.start()) + 1: text.find("\n", m.start())].strip()
        findings.append(Finding(
            rule=rule, severity=sev, category=cat, title=title,
            detail=f"`{tok}` occurs at {file}:{ln}.",
            file=file, line=ln, evidence=snippet[:200], suggestion=sugg,
        ))

    for m in _SET_OPTION_RE.finditer(masked):
        opt, val = m.group(1), m.group(2)
        rule = _OPTION_RULES.get(opt)
        if rule is None:
            continue
        sev, cat, title, trigger, sugg = rule
        if trigger is not None and val != trigger:
            continue
        ln = line_number(text, m.start())
        findings.append(Finding(
            rule=f"V-opt-{opt}", severity=sev, category=cat, title=title,
            detail=f"`set_option {opt} {val}` at {file}:{ln}.",
            file=file, line=ln, evidence=m.group(0), suggestion=sugg,
        ))

    # #exit silently truncates a file: anything after it (incl. errors) is ignored.
    for m in _EXIT_RE.finditer(masked):
        ln = line_number(text, m.start())
        findings.append(Finding(
            rule="V-exit", severity=Severity.HIGH, category="hygiene",
            title="`#exit` truncates the file",
            detail=f"`#exit` at {file}:{ln} stops elaboration; declarations *after* it (and their errors) are silently skipped.",
            file=file, line=ln, evidence="#exit",
            suggestion="Check whether a `sorry`/error hides below the #exit, and whether headline decls are above or below it.",
        ))
    return findings
