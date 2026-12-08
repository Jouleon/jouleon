#!/usr/bin/env python3
"""Oracle for field2d/axisym-solenoid-saturation: non-linear L(I) of a long solenoid on a
saturating core (axisymmetric custom F2, Newton) against the 1D magnetic circuit of the
infinite solenoid: H0 = N·I/H in the core, B_core = B(H0) read from the B-H table at a table
point (each current is chosen so that H0 is one), flux linkage from ``axisym_solenoid.py``.

Usage: python3 tests/reference/field2d/axisym-solenoid-saturation/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

oracle_util.bootstrap(__file__)
import axisym_solenoid as sol  # noqa: E402


def compute(inp: dict) -> dict:
    model = inp["model"]
    g = sol.geometry(model)
    table = next(m for m in model["materials"] if m["name"] == "core")["bh_curve"]
    points = []
    for i in inp["bh_currents"]:
        h0 = g["n"] * i / g["h"]
        (b,) = [bb for hh, bb in table if abs(hh - h0) <= 1e-9 * h0]
        psi = sol.flux_linkage(g, i, b)
        points.append({"current_a": i, "flux_linkage_wb": psi, "l_apparent_h": psi / i})
    return {"inductance_curves": [{"coil": "coil", "points": points}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=0.0)
