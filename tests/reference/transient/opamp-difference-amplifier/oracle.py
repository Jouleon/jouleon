#!/usr/bin/env python3
"""Oracle for transient/opamp-difference-amplifier: difference amplifier with an ideal amplifier,
matched and with one resistor 1 % off.

Route: nodal equations of the two input nodes and the output with a finite amplifier gain A
(NumPy linear solve), Richardson-extrapolated in 1/A; the closed form
v_out = v2·R4/(R3 + R4)·(1 + R2/R1) − v1·R2/R1 is the self-check.

Usage: python3 tests/reference/transient/opamp-difference-amplifier/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402


def solve(v1, v2, r1, r2, r3, r4, gain) -> float:
    """Unknowns v_n, v_p, v_out: KCL at n and p (no input current), v_out = A·(v_p − v_n)."""
    m = np.array([
        [1 / r1 + 1 / r2, 0.0, -1 / r2],
        [0.0, 1 / r3 + 1 / r4, 0.0],
        [gain, -gain, 1.0],
    ])
    rhs = np.array([v1 / r1, v2 / r3, 0.0])
    return float(np.linalg.solve(m, rhs)[2])


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v1, v2 = el["V1"]["v"], el["V2"]["v"]
    out = {}
    for tag in ("a", "b"):
        r1, r2, r3, r4 = (el[f"R{k}{tag}"]["r"] for k in (1, 2, 3, 4))
        # Error of the finite gain is (1 + R2/R1)/A: extrapolate two gains to 1/A = 0.
        lo, hi = solve(v1, v2, r1, r2, r3, r4, 1e6), solve(v1, v2, r1, r2, r3, r4, 1e7)
        extrapolated = hi + (hi - lo) / 9.0
        closed = v2 * r4 / (r3 + r4) * (1 + r2 / r1) - v1 * r2 / r1
        assert abs(extrapolated - closed) < 1e-9 * max(abs(closed), 1.0), (extrapolated, closed)
        out[f"v_out_{tag}"] = [closed] * len(inp["sample_times"])
    return {"samples": out}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-11)
