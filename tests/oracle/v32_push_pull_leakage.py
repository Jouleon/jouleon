#!/usr/bin/env python3
"""Oracle for ``topology/push-pull-leakage`` (jouleon-core 3.16.0): turn-on energy of a push-pull whose
load current commutates through the transformer leakage.

The switch turns on at i = (I_out − ΔI/2)/n against V_in: both switches are off before, so each half
winding has 0 V. It turns off at (I_out + ΔI/2)/n against 2·V_in. Reference energies scale with I and V.

Current rise of a square-law channel whose gate voltage rises at a constant rate: i(t) = I_ref·(t/t_ri)²
with t_ri = E_on,ref/(V_ref·I_ref). Route (a) is the closed form di/dt = i/t at the end of the rise;
route (b) finds the rise time to i numerically on a time grid. The inductance L of the commutation loop takes
its share of V_in like L·di/dt : V_in, so E_on(L)/E_on(0) = V_in/(V_in + L·di/dt).

L from the four windings: l_lk/2 on each primary half, l_lk/(2·n²) on each secondary half. While both
rectifiers conduct, the unknowns di_p, di_a, di_b and the voltage v of one secondary half follow from the
primary loop, the loop of both secondary halves, the ampere-turns and the constant output current; the linear
system is solved numerically. Clamp: at the turn-off the same L resets with I_off against V_cl − V_in into
V_cl = 3·V_in; the energy into V_cl is integrated over the ramp. The model is an estimate; its check against
simulated switching edges is ``tests/push_pull_leakage.rs`` in jouleon-core. NumPy only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case  # noqa: E402
from v23_push_pull import closed  # noqa: E402

CASE = "topology/push-pull-leakage"


def loop_inductance(l_lk: float, n: float) -> float:
    """V/(di_p/dt) of the commutation at V = 1 V; unknowns di_p, di_a, di_b, v."""
    l_p, l_s = l_lk / 2, l_lk / (2 * n * n)
    a = np.array(
        [
            [l_p, 0.0, 0.0, n],  # V = l_p·di_p + n·v
            [0.0, -l_s, l_s, 2.0],  # v − l_s·di_a = −v − l_s·di_b
            [n, -1.0, 1.0, 0.0],  # n·i_p = i_a − i_b
            [0.0, 1.0, 1.0, 0.0],  # i_a + i_b = I_out
        ]
    )
    return 1.0 / np.linalg.solve(a, np.array([1.0, 0.0, 0.0, 0.0]))[0]


def result(inp: dict) -> dict:
    out = closed(inp)
    d, v_in, f = inp["switches_device"], inp["v_in"], inp["f_sw"]
    i_on, i_off = out["switches"]["a"]["i_on_a"], out["switches"]["a"]["i_off_a"]
    t_ri = d["e_on_ref"] / (d["v_ref"] * d["i_ref"])
    slope = d["i_ref"] / t_ri * (i_on / d["i_ref"]) ** 0.5
    t = np.linspace(0.0, t_ri, 2_000_001)
    rise = np.interp(i_on, d["i_ref"] * (t / t_ri) ** 2, t)
    assert_close("current rise", i_on / rise, slope, 1e-6)
    l_loop = loop_inductance(inp["l_lk"], inp["n"])
    factor = v_in / (v_in + l_loop * slope)
    e_on = d["e_on_ref"] * (i_on / d["i_ref"]) * (v_in / d["v_ref"]) * factor
    e_off = d["e_off_ref"] * (i_off / d["i_ref"]) * (2 * v_in / d["v_ref"])
    for s in ("a", "b"):
        out["switches"][s]["switching_w"] = (e_on + e_off) * f
    out["l_lk_h"] = inp["l_lk"]
    # Current ramp from I_off to 0 with −(V_cl − V_in)/L; V_cl absorbs V_cl·∫i dt, twice per period.
    v_cl = 3 * v_in
    ramp = np.linspace(0.0, l_loop * i_off / (v_cl - v_in), 1001)
    i = i_off - (v_cl - v_in) / l_loop * ramp
    out["clamp_w"] = 2 * f * v_cl * float(np.sum((i[1:] + i[:-1]) / 2 * np.diff(ramp)))
    return out


def main() -> int:
    return check_cases({CASE: result(load_case(CASE)["input"])}, 1e-9, 1e-12)


if __name__ == "__main__":
    sys.exit(main())
