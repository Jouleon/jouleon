#!/usr/bin/env python3
"""Oracle for mission/periodic-square: one RC element under a square load, periodic steady state.

Route 1 (stored): closed form of the periodic steady state,
θ_max = P·R·(1 − e^{−t_on/τ})/(1 − e^{−T/τ}), θ_min = θ_max·e^{−(T − t_on)/τ}.
Route 2 (self-check): march the exact interval solution from θ = 0 through all periods and
compare the last period with route 1; rainflow cycles of the marched samples by an
independent ASTM E1049-85 §5.4.4 implementation (mission_oracle.rainflow_astm).

Usage: python3 tests/reference/mission/periodic-square/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import mission_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    inp = mo.tool_input(inp)
    (el,) = inp["thermal"]["elements"]
    r, tau = el["r"], el["tau"]
    prof, opt = inp["profile"], inp["options"]
    t0, t_on_abs, t1 = prof["time"]
    p_on, p_off = prof["values"][0][0], prof["values"][1][0]
    assert p_off == 0.0 and prof["interpolation"] == "step"
    t_on, period, reps = t_on_abs - t0, t1 - t0, prof["repeat"]
    t_a, h_max = opt["t_ambient"], opt["h_max"]
    th_max, th_min = mo.periodic_square_extrema(r, tau, p_on, t_on, period)
    # Route 2: exact march, steps per segment as the tool's time grid.
    n_on, n_off = math.ceil(t_on / h_max), math.ceil((period - t_on) / h_max)
    theta, samples = 0.0, [0.0]
    for _ in range(reps):
        for n, seg, p in ((n_on, t_on, p_on), (n_off, period - t_on, 0.0)):
            for _ in range(n):
                theta = mo.rc_rise(theta, r, tau, p, seg / n)
                samples.append(theta)
    per = n_on + n_off
    last_max = samples[-1 - n_off]
    assert abs(last_max - th_max) < 1e-12 * th_max, (last_max, th_max)
    assert abs(samples[-1] - th_min) < 1e-12 * th_max, (samples[-1], th_min)
    cycles = mo.rainflow_astm([t_a + x for x in samples])
    t_j = [t_a + x for x in samples]
    # Stored (route 1) values at the end of the last on-phase and of the last period.
    t_j[-1 - n_off], t_j[-1] = t_a + th_max, t_a + th_min
    return {"t_j": [t_j], "t_j_max": [t_a + th_max], "energy": [p_on * t_on * reps],
            "cycles": [cycles], "steps": per * reps,
            "derived": {"range_k": th_max - th_min}}


if __name__ == "__main__":
    # Closed form vs. exact march agree to 1e-12 (asserted); rounding only.
    oracle_util.run(__file__, compute, rel_tol=1e-11, abs_tol=1e-12)
