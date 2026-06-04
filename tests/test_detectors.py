"""Unit + end-to-end tests for the deterministic vacuity detectors."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vacuity import scan_repo, Severity  # noqa: E402
from vacuity.aliasing import analyze_declarations  # noqa: E402
from vacuity.axioms import build_audit, classify, parse_print_axioms  # noqa: E402
from vacuity.leanlex import parse_decls  # noqa: E402
from vacuity.tokens import scan_tokens  # noqa: E402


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
# statement parsing (the shared helper kept after the triviality/bridges deciders
# were removed — judgement of triviality/bridges/faithfulness is now the agent's)
# --------------------------------------------------------------------------- #
def test_conclusion_after_arrows():
    from vacuity.leanlex import conclusion_after_arrows
    assert conclusion_after_arrows("∀ n : Nat, 0 ≤ n → P n → Q n") == "Q n"
    assert conclusion_after_arrows("a = b").strip() == "a = b"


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
def test_scan_records_alias_as_observation(tmp_path: Path):
    # The deterministic layer no longer DECIDES vacuity from an alias / trivial-def
    # pattern — it records the fact as an advisory observation (INFO) for the agent,
    # whose verdict comes from kernel + keyword facts only.
    (tmp_path / "M.lean").write_text(
        "def NP : Set Nat := Set.univ\n"
        "def P := NP\n"
        "theorem p_equals_np : P = NP := rfl\n"
    )
    v = scan_repo(tmp_path, theorem_names=["p_equals_np"])
    rules = {f.rule for f in v.findings}
    assert rules & {"V4-alias", "V4-trivial-def"}                       # the fact is recorded
    assert all(f.severity == Severity.INFO for f in v.findings if f.rule.startswith("V4"))
    assert v.label == "NO-VACUITY-SIGNAL"  # certain-facts verdict; the agent calls VACUOUS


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
    # surfaced as an advisory observation (INFO) for the agent, not a verdict driver
    obs = [f for f in v.findings if f.rule == "V6-autoimplicit-undef"]
    assert obs and obs[0].severity == Severity.INFO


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


# --------------------------------------------------------------------------- #
# fact-gathering helpers (the agent's evidence; they judge, the scripts don't)
# --------------------------------------------------------------------------- #
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))


def test_lean_facts_surfaces_unfold_chain(tmp_path: Path):
    from lean_facts import facts_for
    (tmp_path / "M.lean").write_text(
        "/-- The conjecture: P = NP. -/\n"
        "def Conjecture : Prop := True\n"
        "theorem p_equals_np : Conjecture := by trivial\n")
    facts = facts_for(tmp_path, theorem_names=["p_equals_np"])
    [h] = facts["headline"]
    assert h["conclusion"] == "Conjecture"
    assert h["unfolds"].get("Conjecture") == "True"  # the agent sees it reduces to True


def test_make_brief_is_decision_ordered(tmp_path: Path):
    from make_brief import build
    (tmp_path / "M.lean").write_text(
        "def Conjecture : Prop := True\n"
        "theorem p_equals_np : Conjecture := by trivial\n")
    brief, facts, cmp = build(tmp_path, theorem=["p_equals_np"])
    assert "Conjecture := True" in brief                       # the unfold fact is laid out
    for section in ("Soundness", "unfolded", "Paper vs Lean", "Decision", "faithful?"):
        assert section in brief
