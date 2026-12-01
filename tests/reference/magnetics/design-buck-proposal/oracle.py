#!/usr/bin/env python3
"""Oracle for magnetics/design-buck-proposal: turns / gap proposal for the buck inductor of
examples/projects/buck-inductor-design.jouleon, by hand (../design_oracle.py: propose).

Usage: python3 tests/reference/magnetics/design-buck-proposal/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import design_oracle as do  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    a = do.project_inputs(inp["project"])
    target = {**inp["target"], "t_ambient": a["t_a"]}
    assert inp["target"]["t_ambient"] == a["t_a"]
    out = do.propose(a["core"], a["mat"], a["d"], a["d_outer"], a["fr"], a["f"], a["i_dc"],
                     a["d_i"], a["duty"], target)
    print(f"  closest B̂/(k·B_sat) to 1 over all N: {out['_closest_b_ratio']:.3e} (relative)")
    assert out["_closest_b_ratio"] > 1e-3, "a candidate decision would hang on rounding"
    return out


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-8, abs_tol=1e-12)
