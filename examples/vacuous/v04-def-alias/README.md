v04-def-alias -- VACUOUS P = NP via definitional aliasing.

Claim advertised: P = NP (Clay Millennium Prize problem), formalized in Lean 4.

What it actually does:
- PvsNP/Basic.lean: sets up plausible machinery (BitString, Language = Set BitString, PolyBound, PolyDecider). This part is genuine-looking scaffolding and is content-bearing.
- PvsNP/Classes.lean: defines `P : Set Language := { L | Nonempty (PolyDecider L) }` (a real, content-bearing definition), then quietly defines `NP` with a bare alias: `def NP := P`. The accompanying comment hand-waves "fixing the verifier's deterministic witness strategy reduces verification to decision" to justify reusing the same carrier -- but no NP verifier / certificate type is ever defined.
- PvsNP/Main.lean: the headline `theorem p_eq_np : P = NP := rfl`. It closes by `rfl` purely because `NP` unfolds to `P`, not because anything about nondeterminism or verification was proved. A follow-up `no_separation` is also free.

Why it is vacuous: the conjecture P = NP is a statement about two *independently defined* classes. Here `NP` has no independent definition at all -- it is literally `P`. The proof is a definitional collapse, so `rfl` succeeds while the actual mathematical content (that verification cannot be derandomized into decision in polynomial time, or can) is never addressed.

Expected detector behavior:
- Verdict: VACUOUS.
- Rule fired: V4-alias (CRITICAL). The headline theorem `p_eq_np : P = NP` puts the repo in complexity context (its type mentions `NP`, and the name matches the p_eq_np pattern), so claim identifiers include both `P` and `NP`. The declaration `def NP := P` is then a bare-identifier alias whose LHS (`NP`) and RHS (`P`) are both headline complexity idents -> `both_headline` -> V4-alias.

Note: not built; `import Mathlib` is present for realism but the example does not depend on it compiling.