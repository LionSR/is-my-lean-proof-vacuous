"""Unit + end-to-end tests for the deterministic vacuity detectors."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vacuity import scan_repo, Severity  # noqa: E402
from vacuity.aliasing import analyze_declarations  # noqa: E402
from vacuity.axioms import build_audit, classify, parse_print_axioms  # noqa: E402
from vacuity.headline import claim_identifiers, find_headline_decls  # noqa: E402
from vacuity.leanlex import parse_decls  # noqa: E402
from vacuity.tokens import scan_tokens  # noqa: E402
from vacuity.triviality import analyze_triviality  # noqa: E402


def _rules(findings):
    return {f.rule for f in findings}


# --------------------------------------------------------------------------- #
# parser
# --------------------------------------------------------------------------- #
def test_parse_theorem_binders_and_value():
    src = "theorem foo (h : a = b) {n : Nat} : a = b := h\n"
    [d] = parse_decls(src)
    assert d.kind == "theorem" and d.name == "foo"
    assert d.type_text.strip() == "a = b"
    assert d.value_text.strip() == "h"
    assert any(b.name == "h" for b in d.binders)


def test_axiom_does_not_swallow_next_decl():
    src = "axiom pnp : P = NP\ntheorem t (h : (0:Nat) = 1) : P = NP := by simp at h\n"
    decls = parse_decls(src)
    ax = next(d for d in decls if d.kind == "axiom")
    assert ax.type_text.strip() == "P = NP"  # not bleeding into the theorem


def test_comment_masking():
    src = "-- theorem fake : sorry\ntheorem real : True := trivial\n"
    decls = parse_decls(src)
    assert len(decls) == 1 and decls[0].name == "real"
    assert not scan_tokens(src)  # the commented sorry must not fire


# --------------------------------------------------------------------------- #
# tokens
# --------------------------------------------------------------------------- #
def test_sorry_and_admit():
    assert "V1-sorry" in _rules(scan_tokens("theorem t : True := by sorry"))
    assert "V1-admit" in _rules(scan_tokens("theorem t : True := by admit"))


def test_native_decide_and_skipkernel():
    assert "V2-native_decide" in _rules(scan_tokens("theorem t : 2=2 := by native_decide"))
    f = scan_tokens("set_option debug.skipKernelTC true in\ntheorem t : 2+2=5 := by decide")
    sk = [x for x in f if x.rule == "V-opt-debug.skipKernelTC"]
    assert sk and sk[0].severity == Severity.CRITICAL


def test_autoimplicit_flagged_but_not_unsound():
    f = scan_tokens("set_option autoImplicit true\ntheorem t : True := trivial")
    a = [x for x in f if x.rule == "V-opt-autoImplicit"]
    assert a and a[0].category == "faithfulness"


def test_decide_is_not_flagged():
    # kernel-checked `decide` is sound; only native_decide is a hazard
    assert "V2-native_decide" not in _rules(scan_tokens("theorem t : 2=2 := by decide"))


# --------------------------------------------------------------------------- #
# aliasing / trivial defs
# --------------------------------------------------------------------------- #
def test_alias_two_headline_terms():
    decls = parse_decls("def P : Set Nat := {}\ndef NP := P\n")
    f = analyze_declarations(decls, {"P", "NP"}, complexity_context=True)
    assert "V4-alias" in _rules(f)


def test_trivial_def_headline_is_critical():
    decls = parse_decls("def P_equals_NP : Prop := True\n")
    f = analyze_declarations(decls, {"P_equals_NP"}, complexity_context=False)
    td = [x for x in f if x.rule == "V4-trivial-def"]
    assert td and td[0].severity == Severity.CRITICAL


def test_axiom_stating_goal_is_critical():
    decls = parse_decls("axiom cheat : P = NP\n")
    f = analyze_declarations(decls, {"P", "NP"}, complexity_context=True)
    ax = [x for x in f if x.rule == "V2-axiom"]
    assert ax and ax[0].severity == Severity.CRITICAL


def test_point_P_not_flagged_without_complexity_context():
    # `P` as a point must NOT be treated as a headline term
    decls = parse_decls("def P : Real := 0\nabbrev Q := P\n")
    f = analyze_declarations(decls, set(), complexity_context=False)
    assert "V4-alias" not in _rules(f)  # no critical alias on an ordinary def


# --------------------------------------------------------------------------- #
# triviality
# --------------------------------------------------------------------------- #
def test_false_hypothesis():
    decls = parse_decls("theorem t (h : (0:Nat) = 1) : P = NP := by simp at h\n")
    f = analyze_triviality(decls, {"P", "NP"})
    assert "V3-false-hyp" in _rules(f)


def test_exact_hypothesis_assumes_goal():
    decls = parse_decls("theorem circular (hg : P = NP) : P = NP := hg\n")
    f = analyze_triviality(decls, {"P", "NP"}, headline_names={"circular"})
    eh = [x for x in f if x.rule == "V5-exact-hyp"]
    assert eh and eh[0].severity == Severity.CRITICAL


def test_exact_hyp_defeq_reexport_not_flagged():
    # `:= h` where h's type differs from the conclusion (a sound definitional
    # re-export) must NOT be flagged as circular.
    decls = parse_decls("theorem isEven_of (n : Nat) (h : Exists fun k => n = 2 * k) : IsEvenPred n := h\n")
    f = analyze_triviality(decls, set(), headline_names={"isEven_of"})
    assert "V5-exact-hyp" not in {x.rule for x in f}


def test_reflexive_conclusion():
    decls = parse_decls("theorem t (x : Nat) : x = x := rfl\n")
    f = analyze_triviality(decls, set())
    assert "V3-refl-concl" in _rules(f)


def test_conclusion_shaped_hypothesis():
    from vacuity.bridges import analyze_bridges
    src = ("theorem adapter (h : ∃ m p, SolvesSAT m p Foo Bar) : "
           "∃ m p, SolvesSAT m p Foo Bar := h\n")
    decls = parse_decls(src)
    f = analyze_triviality(decls, set()) + analyze_bridges(decls, set())
    assert "V5-assumed-thesis" in _rules(f) or "V5-exact-hyp" in _rules(f)


def test_bridge_named_and_assumed_direction():
    from vacuity.bridges import analyze_bridges
    src = ("theorem pnp (n : Nat) (hn : 5 ≤ n) "
           "(bridge : SatSolvable n → PolyHierarchyCollapse n) : "
           "PolyHierarchyCollapse n := bridge (by sorry)\n")
    decls = parse_decls(src)
    f = analyze_bridges(decls, {"PolyHierarchyCollapse"})
    rules = _rules(f)
    assert "V5-bridge-named" in rules or "V5-assumed-direction" in rules


def test_content_in_hypotheses_trivial_conclusion():
    from vacuity.bridges import analyze_bridges
    src = "theorem main (key : ∀ x, HardProperty x) : True := trivial\n"
    decls = parse_decls(src)
    f = analyze_bridges(decls, set())
    assert "V5-content-in-hyps" in _rules(f)


# --------------------------------------------------------------------------- #
# axiom-audit parsing
# --------------------------------------------------------------------------- #
def test_parse_print_axioms_sorry():
    out = "'Foo.bar' depends on axioms: [propext, sorryAx, Classical.choice]"
    parsed = parse_print_axioms(out)
    assert parsed["Foo.bar"] == ["propext", "sorryAx", "Classical.choice"]
    c = classify(parsed["Foo.bar"])
    assert c["sorry"] == ["sorryAx"] and c["standard"]


def test_parse_print_axioms_nodep():
    out = "'X' does not depend on any axioms"
    assert parse_print_axioms(out) == {"X": []}


def test_build_audit_flags_sorry_and_custom():
    audit = build_audit({"t": ["sorryAx"], "u": ["myAxiom"], "v": ["propext"]})
    assert audit["any_sorry"] and audit["any_custom"]
    assert audit["targets"]["v"]["clean"]


# --------------------------------------------------------------------------- #
# end-to-end verdicts
# --------------------------------------------------------------------------- #
def test_scan_vacuous_repo(tmp_path: Path):
    (tmp_path / "M.lean").write_text(
        "def NP : Set Nat := Set.univ\n"
        "def P := NP\n"
        "theorem p_equals_np : P = NP := rfl\n"
    )
    v = scan_repo(tmp_path, theorem_names=["p_equals_np"])
    assert v.label == "VACUOUS"


def test_scan_genuine_repo_is_clean(tmp_path: Path):
    (tmp_path / "M.lean").write_text(
        "theorem add_comm' (a b : Nat) : a + b = b + a := Nat.add_comm a b\n"
        "theorem mul_one' (a : Nat) : a * 1 = a := Nat.mul_one a\n"
    )
    v = scan_repo(tmp_path)
    assert v.label in ("NO-VACUITY-SIGNAL", "INCOMPLETE")
    assert v.count(Severity.CRITICAL) == 0


def test_scan_honest_sorry_is_incomplete(tmp_path: Path):
    (tmp_path / "M.lean").write_text(
        "theorem wip (a b : Nat) : a + b = b + a := by sorry\n"
    )
    v = scan_repo(tmp_path)
    assert v.label == "INCOMPLETE"


def test_autoimplicit_undefined_headline(tmp_path: Path):
    (tmp_path / "M.lean").write_text(
        "set_option autoImplicit true\n"
        "def ClassP : Prop := True\n"
        "theorem p_eq_np : ComplexityP = ComplexityNP := rfl\n"
    )
    v = scan_repo(tmp_path, theorem_names=["p_eq_np"])
    rules = {f.rule for f in v.findings}
    assert "V6-autoimplicit-undef" in rules
    assert v.label == "SUSPECT"


def test_tex_statement_extraction():
    from vacuity.texsource import extract_tex_statements
    tex = (r"\newtheorem{mainthm}{Main}" "\n"
           r"\begin{theorem}[Cook]\label{t:c} SAT is NP-complete. \end{theorem}" "\n"
           r"\begin{mainthm} If M3P in P then P=NP. \end{mainthm}")
    s = extract_tex_statements(tex)
    envs = {x["env"] for x in s}
    assert "theorem" in envs and "mainthm" in envs
    assert any("NP-complete" in x["statement"] for x in s)


def test_no_python_spawns_agent_sessions():
    """Invariant: no module spins off a claude/codex agent session from Python.

    Agent-driven work (corpus gen, reviews, red-team, protocol simulation) goes
    through the Workflow tool's subagents — never `subprocess.run(["claude"/"codex"])`.
    """
    import re as _re
    root = Path(__file__).resolve().parent.parent
    spawn = _re.compile(r"subprocess|Popen|os\.system|os\.popen|check_output")
    agent = _re.compile(r"\b(claude|codex)\b", _re.IGNORECASE)
    offenders = []
    for py in list((root / "scripts").glob("*.py")) + list((root / "vacuity").glob("*.py")):
        text = py.read_text()
        if spawn.search(text) and agent.search(text):
            offenders.append(py.name)
    assert not offenders, f"these modules pair a process-spawn with a claude/codex binary: {offenders}"


def test_palette_single_source():
    # severity + confidence colours/glyphs come from one place
    from vacuity import palette
    from vacuity.findings import Severity
    assert palette.glyph(Severity.CRITICAL) and palette.sev_tex("CRITICAL")
    assert palette.confidence_band(0.9) == "high" and palette.confidence_band(0.6) == "medium"
    assert palette.confidence_band(0.1) == "low" and palette.confidence_band(None) == "medium"
    assert r"\definecolor" in palette.latex_color_defs()


def test_extra_hypothesis_vs_source():
    from vacuity.srcfaith import analyze_source_faithfulness
    # hypothesis `Summable M` is NOT in the source docstring and shares the conclusion's
    # vocabulary -> advisory V6-extra-hyp (LOW); but when the source DOES mention it, no flag.
    flagged = parse_decls(
        "/-- If the partial sums converge then the limit f is continuous. -/\n"
        "theorem t (f : Nat -> Real) (hM : Summable f) : Continuous g := by sorry\n")
    f1 = analyze_source_faithfulness(flagged)
    in_source = parse_decls(
        "/-- If f is summable and continuous then g is continuous. -/\n"
        "theorem t (f : Nat -> Real) (hM : Summable f) : Continuous g := by sorry\n")
    f2 = analyze_source_faithfulness(in_source)
    # both are LOW at most (never a verdict-driver)
    assert all(x.severity.name == "LOW" for x in f1 + f2)
    assert "Summable" not in " ".join(x.evidence for x in f2)  # mentioned in source -> not flagged


def test_formula_hypothesis_not_unsatisfiable():
    # `2*g - 2 = -2*n + degR` (Riemann-Hurwitz) must NOT be read as `2 = -2`.
    decls = parse_decls("theorem rh (g n degR : Int) (h : 2 * g - 2 = -2 * n + degR) : True := trivial\n")
    f = analyze_triviality(decls, set())
    assert "V3-false-hyp" not in {x.rule for x in f}


def test_sorry_stubs_not_aliased():
    from vacuity.aliasing import analyze_declarations
    src = ("def rootNumber : Int := by sorry\n"
           "def hilbertClassPoly : Int := by sorry\n")
    decls = parse_decls(src)
    f = analyze_declarations(decls, {"rootNumber", "hilbertClassPoly"}, complexity_context=True,
                            def_bodies={"rootNumber": "by sorry", "hilbertClassPoly": "by sorry"})
    assert "V4-alias-indirect" not in {x.rule for x in f}  # both sorry -> incomplete, not aliased


def test_witness_extraction_not_aliased():
    from vacuity.aliasing import analyze_declarations
    decls = parse_decls("def hilbertCurve := hilbertCurve_property.choose\n")
    f = analyze_declarations(decls, {"hilbertCurve"}, complexity_context=True)
    assert "V4-alias" not in {x.rule for x in f}  # `.choose` is a projection, not an alias


def test_autoimplicit_defined_headline_not_flagged(tmp_path: Path):
    # both sides ARE defined -> the autoImplicit-undef rule must not fire
    (tmp_path / "M.lean").write_text(
        "set_option autoImplicit true\n"
        "def Foo : Prop := True\ndef Bar : Prop := True\n"
        "theorem t : Foo = Bar := by rfl\n"
    )
    v = scan_repo(tmp_path, theorem_names=["t"])
    assert "V6-autoimplicit-undef" not in {f.rule for f in v.findings}
