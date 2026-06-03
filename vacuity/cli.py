"""Command-line entry point: ``vacuity scan <repo>``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .findings import Severity, Verdict
from .scan import scan_repo

_SEV_GLYPH = {
    Severity.CRITICAL: "✖ CRIT",
    Severity.HIGH: "▲ HIGH",
    Severity.MEDIUM: "● MED ",
    Severity.LOW: "· LOW ",
    Severity.INFO: "  info",
}
_VERDICT_BANNER = {
    "VACUOUS": "VACUOUS — does not establish the claim",
    "UNSOUND-VECTOR": "UNSOUND — relies on a soundness escape hatch",
    "SUSPECT": "SUSPECT — strong tripwires; manual review required",
    "INCOMPLETE": "INCOMPLETE — honest `sorry`/`admit`; not yet a proof",
    "NO-VACUITY-SIGNAL": "NO VACUITY SIGNAL from static layers (not a faithfulness guarantee)",
}


def render_text(v: Verdict) -> str:
    out: list[str] = []
    out.append("=" * 72)
    out.append(f"  VERDICT: {_VERDICT_BANNER.get(v.label, v.label)}")
    out.append(f"  {v.headline}")
    out.append("=" * 72)
    out.append(f"scanned: {v.scanned_files} file(s), {v.scanned_decls} declaration(s)")
    if v.headline_decls:
        out.append("headline theorem(s): " + ", ".join(v.headline_decls))
    counts = ", ".join(f"{s.label}={v.count(s)}" for s in reversed(Severity) if v.count(s))
    out.append("findings: " + (counts or "none"))
    out.append("")
    for f in v.by_severity:
        if f.severity == Severity.INFO and f.rule != "AX-clean":
            continue
        loc = f"{f.file}:{f.line}" if f.file else ""
        head = f"[{_SEV_GLYPH[f.severity]}] {f.rule}  {loc}"
        out.append(head)
        out.append(f"        {f.title}")
        if f.decl:
            out.append(f"        decl: {f.decl}")
        out.append(f"        {f.detail}")
        if f.evidence:
            out.append(f"        evidence: {f.evidence}")
        if f.suggestion:
            out.append(f"        → {f.suggestion}")
        out.append("")
    for n in v.notes:
        out.append(f"note: {n}")
    return "\n".join(out)


def _cmd_scan(args: argparse.Namespace) -> int:
    audit = None
    if args.axioms_json:
        audit = json.loads(Path(args.axioms_json).read_text())
    elif args.run_axioms:
        from scripts.lean_axiom_probe import run_axiom_probe  # type: ignore
        audit = run_axiom_probe(Path(args.repo), theorem_names=args.theorem)

    verdict = scan_repo(Path(args.repo), theorem_names=args.theorem, axiom_audit=audit,
                        include=args.include, exclude=args.exclude)

    if args.format == "json":
        print(verdict.to_json())
    else:
        print(render_text(verdict))
    if args.json_out:
        Path(args.json_out).write_text(verdict.to_json())

    if args.ci:
        bad = {"VACUOUS", "UNSOUND-VECTOR", "SUSPECT", "INCOMPLETE"}
        return 1 if verdict.label in bad else 0
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vacuity", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="statically scan a Lean repo for vacuity signals")
    s.add_argument("repo", help="path to a Lean file or repository root")
    s.add_argument("--theorem", action="append", default=None,
                   help="headline theorem name to focus on (repeatable)")
    s.add_argument("--include", action="append", default=None,
                   help="restrict the scan to this subpath/glob, relative to repo (repeatable)")
    s.add_argument("--exclude", action="append", default=None,
                   help="skip this subpath/glob, relative to repo (repeatable)")
    s.add_argument("--format", choices=("text", "json"), default="text")
    s.add_argument("--json-out", help="also write the JSON verdict to this path")
    s.add_argument("--axioms-json", help="pre-computed #print axioms audit (from the Lean probe)")
    s.add_argument("--run-axioms", action="store_true",
                   help="build the repo and run the Lean #print axioms probe (slow)")
    s.add_argument("--ci", action="store_true", help="exit non-zero on any actionable verdict")
    s.set_defaults(func=_cmd_scan)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
