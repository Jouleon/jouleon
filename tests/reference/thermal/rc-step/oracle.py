#!/usr/bin/env python3
"""Oracle for thermal/rc-step: junction temperature of a single RC element after a power step,
from the matrix exponential of the Cauer state-space model.

Usage: python3 tests/reference/thermal/rc-step/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402


def compute(inp: dict) -> dict:
    r = [e["r_th"] for e in inp["cauer"]]
    c_th = [e["c_th"] for e in inp["cauer"]]
    a, b, c = th.cauer_state_space(r, c_th)
    p, t_a = inp["power_w"], inp["t_ambient"]
    return {"t_j_c": [t_a + p * th.step_response(a, b, c, t) for t in inp["times"]]}


if __name__ == "__main__":
    # expm vs. closed form: ~1e-15 relative; 1e-9 is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
