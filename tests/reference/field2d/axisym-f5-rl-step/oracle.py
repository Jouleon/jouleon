#!/usr/bin/env python3
"""Oracle for field2d/axisym-f5-rl-step: axisymmetric F5 winding (long solenoid on a linear
μ_r = 1000 core, stranded, no conducting region) in series with R and a DC step V at t = 0:
i(t) = V/R·(1 − exp(−t·R/L)) with L from the closed form of ``axisym_solenoid.py``.

Usage: python3 tests/reference/field2d/axisym-f5-rl-step/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

oracle_util.bootstrap(__file__)
import axisym_solenoid as sol  # noqa: E402


def compute(inp: dict) -> dict:
    model = inp["model"]
    assert inp["mode"] == "voltage_step" and inp["r_dc"] == 0.0
    l = sol.inductance(sol.geometry(model), sol.mu_r_of(model))
    r, v = inp["r_series"], inp["v_step"]
    samples = [{"t_s": t, "i_a": v / r * (1 - math.exp(-t * r / l))} for t in inp["sample_times"]]
    return {"samples": samples}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=0.0)
