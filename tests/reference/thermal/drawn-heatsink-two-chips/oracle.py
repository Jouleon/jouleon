#!/usr/bin/env python3
"""Oracle for thermal/drawn-heatsink-two-chips: see `drawn_two_chips` in thermal_oracle.py
(linear solve of the three nodes).

Usage: python3 tests/reference/thermal/drawn-heatsink-two-chips/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402


def compute(inp: dict) -> dict:
    r = th.drawn_two_chips(inp)
    return r | {"thermal_nodes": [{}, {}, {}, {"t_c": r["t_sink_mean"]}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
