#!/usr/bin/env python3
"""Kernel-level axiom audit: build a Lean repo and run ``#print axioms`` on its
headline declarations.

This is the *definitive* layer. Source-level obfuscation (a ``sorry`` hidden ten
imports away, an ``axiom`` aliased behind a helper) cannot survive it: the kernel
reports the true transitive axiom closure of whatever it actually accepted.

Strategy, degrading gracefully at every step:

1. discover the library modules to import (from ``lakefile``/top-level aggregators);
2. write a scratch ``VacuityProbe.lean`` that imports them and ``#print axioms`` each
   target (qualified names preferred);
3. ``lake build`` (bounded) so dependencies are compiled, then ``lake env lean`` the
   probe and parse stdout;
4. if the build or any step fails/timeouts, return ``ran=False`` with the reason so
   the static verdict still stands.

Usage::

    python3 scripts/lean_axiom_probe.py REPO --theorem Foo.bar --theorem Baz.qux
    python3 scripts/lean_axiom_probe.py REPO --auto            # auto-detect headlines
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vacuity.axioms import build_audit, parse_print_axioms, unresolved_targets  # noqa: E402
from vacuity.headline import find_headline_decls, qualified_name  # noqa: E402
from vacuity.leanlex import parse_decls, read_lean_files  # noqa: E402

PROBE_NAME = "VacuityProbe.lean"


def discover_modules(repo: Path) -> list[str]:
    """Best-effort list of importable module names for the repo's own library."""
    modules: list[str] = []
    # 1. lakefile.lean / lakefile.toml `lean_lib` roots.
    for lf in (repo / "lakefile.lean", repo / "lakefile.toml"):
        if lf.exists():
            txt = lf.read_text(errors="replace")
            modules += re.findall(r'lean_lib\s+[«"]?([A-Za-z_][\w]*)', txt)
            modules += re.findall(r'(?m)^\s*name\s*=\s*"([A-Za-z_][\w]*)"', txt)
    # 2. top-level aggregator files `Foo.lean` next to a `Foo/` dir.
    for p in sorted(repo.glob("*.lean")):
        if p.stem == "VacuityProbe":
            continue
        if (repo / p.stem).is_dir():
            modules.append(p.stem)
    # de-dup, preserve order
    seen: set[str] = set()
    out = []
    for m in modules:
        if m not in seen:
            seen.add(m)
            out.append(m)
    return out


def _module_of_relpath(rel: str) -> str:
    """`MembershipProject/Core/N_PEqualsNP.lean` -> `MembershipProject.Core.N_PEqualsNP`."""
    return rel[:-5].replace("/", ".") if rel.endswith(".lean") else rel.replace("/", ".")


def _all_decls_with_modules(repo: Path):
    """Return (decls, texts, module_by_file)."""
    decls = []
    texts: dict[str, str] = {}
    module_by_file: dict[str, str] = {}
    for f in read_lean_files(repo):
        t = f.read_text(errors="replace")
        rel = str(f.relative_to(repo))
        texts[rel] = t
        module_by_file[rel] = _module_of_relpath(rel)
        decls.extend(parse_decls(t, file=rel))
    return decls, texts, module_by_file


def _targets_with_modules(repo: Path, theorem_names: list[str] | None):
    """Resolve targets to (fqn, module) pairs so we import the defining module."""
    decls, texts, module_by_file = _all_decls_with_modules(repo)
    if theorem_names:
        wanted = {n.split(".")[-1] for n in theorem_names}
        chosen = [d for d in decls if d.name and d.name.split(".")[-1] in wanted]
    else:
        chosen = find_headline_decls(decls)
    pairs = []
    seen = set()
    for d in chosen:
        fqn = qualified_name(d, texts.get(d.file, ""))
        mod = module_by_file.get(d.file, "")
        key = (fqn, mod)
        if key not in seen:
            seen.add(key)
            pairs.append((fqn, mod))
    return pairs


def _auto_headline_fqns(repo: Path) -> list[str]:
    return [fqn for fqn, _ in _targets_with_modules(repo, None)]


def write_probe(repo: Path, modules: list[str], targets: list[str]) -> Path:
    lines = [f"import {m}" for m in modules]
    lines.append("")
    for t in targets:
        lines.append(f"#print axioms {t}")
    probe = repo / PROBE_NAME
    probe.write_text("\n".join(lines) + "\n")
    return probe


def run_axiom_probe(
    repo: Path,
    *,
    theorem_names: list[str] | None = None,
    modules: list[str] | None = None,
    build: bool = True,
    build_timeout: int = 1800,
    lean_timeout: int = 600,
) -> dict:
    repo = Path(repo).resolve()
    # Resolve each target to (fqn, defining-module) so the probe imports exactly the
    # module that defines it (a lib aggregator often does not re-export it).
    pairs = _targets_with_modules(repo, theorem_names)
    targets = [fqn for fqn, _ in pairs]
    target_modules = [m for _, m in pairs if m]
    if not targets:
        return build_audit({}, ran=False, error="no headline targets to audit")

    # Prefer the modules that actually DEFINE the targets — a lib aggregator may
    # not be built (or may not re-export them). Fall back to discovery only if we
    # could not resolve any defining module.
    modules = modules or target_modules or discover_modules(repo)
    modules = list(dict.fromkeys(modules))
    if not modules:
        return build_audit({}, ran=False, error="could not discover any library module to import")

    probe = write_probe(repo, modules, targets)
    try:
        if build:
            r = subprocess.run(["lake", "build"], cwd=repo, capture_output=True,
                               text=True, timeout=build_timeout)
            if r.returncode != 0:
                return build_audit({}, ran=False,
                                   error=f"`lake build` failed (rc={r.returncode}). tail:\n"
                                         + "\n".join((r.stderr or r.stdout).splitlines()[-15:]))
        r = subprocess.run(["lake", "env", "lean", PROBE_NAME], cwd=repo,
                           capture_output=True, text=True, timeout=lean_timeout)
        out = (r.stdout or "") + "\n" + (r.stderr or "")
        per_target = parse_print_axioms(out)
        unresolved = unresolved_targets(out)
        audit = build_audit(per_target, unresolved=unresolved, ran=bool(per_target),
                            error=None if per_target else "no `#print axioms` output parsed:\n" + out[-800:])
        audit["raw_output_tail"] = out[-1200:]
        audit["targets_requested"] = targets
        return audit
    except subprocess.TimeoutExpired as e:
        return build_audit({}, ran=False, error=f"timeout: {e}")
    except FileNotFoundError as e:
        return build_audit({}, ran=False, error=f"lake/lean not found: {e}")
    finally:
        try:
            probe.unlink()
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo")
    p.add_argument("--theorem", action="append", default=None)
    p.add_argument("--module", action="append", default=None)
    p.add_argument("--auto", action="store_true", help="auto-detect headline theorems")
    p.add_argument("--no-build", action="store_true", help="skip `lake build` (assume already built)")
    p.add_argument("--build-timeout", type=int, default=1800)
    p.add_argument("--lean-timeout", type=int, default=600)
    p.add_argument("--json-out")
    args = p.parse_args(argv)
    audit = run_axiom_probe(
        Path(args.repo),
        theorem_names=None if args.auto else args.theorem,
        modules=args.module,
        build=not args.no_build,
        build_timeout=args.build_timeout,
        lean_timeout=args.lean_timeout,
    )
    txt = json.dumps(audit, indent=2)
    print(txt)
    if args.json_out:
        Path(args.json_out).write_text(txt)
    return 0 if audit.get("ran") else 2


if __name__ == "__main__":
    raise SystemExit(main())
