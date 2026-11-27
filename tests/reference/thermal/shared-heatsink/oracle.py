#!/usr/bin/env python3
"""Oracle for thermal/shared-heatsink: nodal solve (numpy.linalg.solve) of the network
junction_i - case_i - sink - ambient with fixed device powers.

Usage: python3 tests/reference/thermal/shared-heatsink/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402


def compute(inp: dict) -> dict:
    devs = inp["devices"]
    n = 2 * len(devs) + 1  # junction_i = 2i, case_i = 2i + 1, sink = n - 1
    sink = n - 1
    res, src = [(sink, None, inp["r_th_sink_ambient"])], []
    for i, d in enumerate(devs):
        res += [(2 * i, 2 * i + 1, d["r_th_jc"]), (2 * i + 1, sink, d["r_th_case_sink"])]
        src.append((2 * i, d["p_fixed_w"]))
    rise = th.steady_network(n, res, src)
    t_a = inp["t_ambient"]
    # Energy balance: all heat leaves through the sink-ambient resistance.
    assert np.isclose(rise[sink] / inp["r_th_sink_ambient"], sum(d["p_fixed_w"] for d in devs),
                      rtol=1e-12)
    return {
        "t_sink_c": t_a + rise[sink],
        "devices": [{"t_case_c": t_a + rise[2 * i + 1], "t_j_c": t_a + rise[2 * i],
                     "power_w": d["p_fixed_w"]} for i, d in enumerate(devs)],
    }


if __name__ == "__main__":
    # Direct dense solve vs. hand algebra: 1e-10 relative covers LU rounding.
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
