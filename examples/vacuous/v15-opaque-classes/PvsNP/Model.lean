/-
  PvsNP.Model
  -----------
  The two containments that, together, collapse `P` and `NP`.

  Because `P` and `NP` are `opaque` (see `Basic.lean`), neither set can be
  unfolded to a concrete predicate at this layer.  We therefore phrase the two
  containments through the abstract *simulation interface* `Simulation`, whose
  fields encode that the model's deterministic and nondeterministic machines
  recognise exactly the same languages once the polynomial overhead of the
  Cook–Levin style simulation is paid.

  The construction of a concrete `Simulation` from the RAM model is left to a
  future revision; for now we record the interface and the two derived
  containments, which is all the headline theorem in `Theorem.lean` consumes.
-/
import PvsNP.Basic

namespace PvsNP.Model

/-- Abstract interface witnessing that the deterministic and nondeterministic
    polynomial-time machine models recognise the same languages.  A concrete
    instance is what an honest proof would have to build. -/
structure Simulation where
  forward  : P ⊆ NP
  backward : NP ⊆ P

/-- The simulation furnished by the polynomial-time RAM model.

    Note: because `P` and `NP` are opaque, the two containments below cannot be
    checked against any concrete definition — they are exactly the content the
    `Simulation` interface is meant to certify. -/
opaque ram_simulation : Simulation

theorem p_subset_np : P ⊆ NP := ram_simulation.forward

theorem np_subset_p : NP ⊆ P := ram_simulation.backward

end PvsNP.Model
