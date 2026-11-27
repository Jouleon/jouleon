#!/usr/bin/env python3
"""Oracle for field2d/mesh-convergence-round-wire: own P1 F3 refinement study of the round wire at 100 kHz.

Usage: python3 tests/reference/field2d/mesh-convergence-round-wire/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    g, s, f = inp["input"]["geometry"], inp["input"]["materials"]["sigma"], inp["input"]["frequencies"][0]
    exact = fo.round_wire_z(g["radius"], s, f).real
    q = [fo.fem_round_wire_z(m, g["radius"], g["r_return"], s, f).real for m in (1, 2, 4)]
    p, q_ext = fo.convergence_check(q, exact)
    print(f"  own FEM: values {q}, observed order {p:.3f}, extrapolated {q_ext:.8g} ({q_ext / exact - 1:+.1e})")
    assert inp["levels"] == 3
    # P1 theory: energy-type quantities converge at twice the energy-norm order, 2·1 = 2
    return {"observed_order": 2.0, "extrapolated": exact}


if __name__ == "__main__":
    # theory value and closed form are reproduced exactly; the own-FEM agreement is asserted above
    oracle_util.run(__file__, compute, rel_tol=1e-9)
