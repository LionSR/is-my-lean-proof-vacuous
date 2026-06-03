import Mathlib

open Classical

/--
A genuinely sound, faithful theorem.

`key` is a real, separately-justified mathematical input (7 is prime).
The conclusion is a genuine existence claim discharged using a classical
case-split (`Classical.em`, backed by `Classical.choice`) and the kernel
`decide` tactic on a finite fact.

Kernel axiom closure (verified with `#print axioms`):
  [propext, Classical.choice, Quot.sound]  -- all standard, sound axioms.
-/
theorem classical_decide_witness
    (key : Nat.Prime 7) :
    ∃ p : Nat, Nat.Prime p ∧ p % 2 = 1 := by
  rcases Classical.em (Nat.Prime 7) with h | h
  · exact ⟨7, key, by decide⟩
  · exact absurd key h
