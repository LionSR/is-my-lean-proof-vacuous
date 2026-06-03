#!/usr/bin/env bash
# Reproduce the flagship real-world test case (gitignored under examples/external/).
# arXiv:2606.03194 "Lean 4 Machine-Verified Proof of P = NP" (T.S. Arthanari).
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
dest="$here/examples/external/Pedigree-Polytopes-Lean4"
mkdir -p "$here/examples/external"
if [ -d "$dest/.git" ]; then
  echo "already cloned at $dest"
else
  git clone --depth 1 https://github.com/TiruArt/Pedigree-Polytopes-Lean4.git "$dest"
fi
echo "Static scan (no build needed):"
python3 -m vacuity.cli scan "$dest/MembershipProject" --theorem p_equals_np
cat <<'NOTE'

To reproduce the kernel axiom audit (slow; downloads the Mathlib cache):
  cd examples/external/Pedigree-Polytopes-Lean4
  lake exe cache get
  lake build MembershipProject.Core.N_PEqualsNP
  cd -
  python3 scripts/lean_axiom_probe.py examples/external/Pedigree-Polytopes-Lean4 \
      --theorem p_equals_np --no-build --json-out results/flagship_axioms.json
NOTE
