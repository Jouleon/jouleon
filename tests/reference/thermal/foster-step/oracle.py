#!/usr/bin/env python3
"""Oracle for thermal/foster-step: Z_th(t) of a Foster network from the matrix exponential
of its state-space model (no exponential sum).

Usage: python3 tests/reference/thermal/foster-step/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402


def compute(inp: dict) -> dict:
    r = [e["r_th"] for e in inp["foster"]]
    tau = [e["tau"] for e in inp["foster"]]
    a, b, c = th.foster_state_space(r, tau)
    return {"r_th": float(np.sum(r)), "z_th": [th.step_response(a, b, c, t) for t in inp["times"]]}


if __name__ == "__main__":
    # expm (Van Loan) vs. closed form: agrees to ~1e-14 relative; 1e-9 is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-15)
