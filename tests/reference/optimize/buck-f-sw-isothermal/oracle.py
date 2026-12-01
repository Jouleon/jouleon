#!/usr/bin/env python3
"""Oracle for optimize/buck-f-sw-isothermal: switching-frequency optimum of a buck with a fixed
inductance at constant junction temperature (issue #193 acceptance 4 in the form the project
model supports; issue #197 acceptance 3).

Model (topology/buck_oracle.py, CCM, I_v = I − ΔI/2 > 0 on the whole interval):
ΔI(f) = k/f, k = (V_in − V_out)·D/L;
P(f) = R·(I² + ΔI²/12) + f·(E_on·(I − ΔI/2) + E_off·(I + ΔI/2))·V_in/(I_ref·V_ref)
     = R·I² + R·k²/(12f²) + f·(E_on + E_off)·I·V_in/(I_ref·V_ref) + const,
dP/df = 0 → f* = (R·k²·I_ref·V_ref/(6·(E_on + E_off)·I·V_in))^(1/3).
Route 2 (self-check): scipy minimize_scalar (bounded, xatol 1e-6 Hz) on the full buck_oracle
loss at T_j = 25 °C must land within 1e-6 of f*. Stored: f* and P(f*) from buck_oracle.

Usage: python3 tests/reference/optimize/buck-f-sw-isothermal/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import optimize

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import buck_oracle  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    p = inp["project"]
    s, op = p["study"], p["study"]["operating_point"]
    lib = {q["id"]: q["library_id"] for q in p["parts"]}
    (dev_id,) = set(lib.values())
    part = buck_oracle.PARTS[dev_id]
    th = p["thermal"]
    assert th["t_ambient"] == 25.0
    for d in th["devices"]:  # negligible thermal path: T_j = 25 °C to ~1e-5 K
        assert d["r_case_ambient"] == 0.0 and sum(e["r"] for e in d["junction_case"]["elements"]) <= 1e-6
    (par,) = inp["project"]["optimizer"]["parameters"]
    assert par["parameter"] == "switching_frequency"
    v_in, v_out, i, l = op["v_in"], op["v_out"], op["i_out"], op["l"]
    k = (v_in - v_out) * (v_out / v_in) / l
    e = part["e_on"] + part["e_off"]
    f_star = (part["r_25"] * k * k * part["i_ref"] * part["v_ref"] / (6 * e * i * v_in)) ** (1 / 3)
    assert par["lower"] < f_star < par["upper"]
    assert i - k / par["lower"] / 2 > 0, "valley current must stay positive on the interval"

    def loss(f):
        q = buck_oracle.compute({"v_in": v_in, "v_out": v_out, "i_out": i, "i_ripple": k / f, "f_sw": f,
                                 "high_side": dev_id, "low_side": dev_id, "t_ambient": 25.0,
                                 "r_th_case_ambient": 1e-300})
        return q["total_w"]

    saved = dict(part)
    buck_oracle.PARTS[dev_id] = {**saved, "r_th_jc": 0.0}
    try:
        num = optimize.minimize_scalar(loss, bounds=(par["lower"], par["upper"]), method="bounded",
                                       options={"xatol": 1e-6})
        p_star = loss(f_star)
    finally:
        buck_oracle.PARTS[dev_id] = saved
    assert abs(num.x / f_star - 1) < 1e-6, (num.x, f_star)
    print(f"  f* = {f_star:.10g} Hz (numerical {num.x:.10g}), P(f*) = {p_star:.10g} W")
    # Shaped like the optimize_design result (mode optimize).
    return {"proposal": {"parameters": [{"value": f_star}], "objective_value": p_star}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
