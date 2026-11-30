#!/usr/bin/env python3
"""Oracle for examples/user-component: evaluate_project of examples/projects/user-component.jouleon
(format 7, high side = embedded component example-user-si-100v, low side = built-in
example-si-100v). Standard library only, no Jouleon.

1. case.json carries the example file unchanged.
2. The embedded record has the values of the built-in example-si-100v (typed in below from
   jouleon-library, the same numbers as PARTS in ../../topology/buck_oracle.py), so the
   project must evaluate exactly like topology/buck-48v-12v-20a-si / examples/buck-inductor
   without inductor.
3. Closed-form mode-1 buck (CCM triangle, linear R_DS(on)(T), linear E_sw scaling) with the
   linear-TC junction fixed point solved in closed form:
   T_j = (T_a + R·(P_sw + P_c0·(1 − 25·α)))/(1 − R·P_c0·α), R = R_th,jc + R_th,ca.

Usage: python3 tests/reference/examples/user-component/oracle.py  (exit 0 = case.json agrees)
"""

import json
import sys
from pathlib import Path

REF = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REF))
import oracle_util  # noqa: E402

# Built-in example-si-100v (jouleon-library, illustrative values, no datasheet).
EXAMPLE_SI_100V = {"r_ds_on_25": 4.0e-3, "r_ds_on_tc": 0.007, "e_on_ref": 60e-6, "e_off_ref": 40e-6,
                   "i_ref": 50.0, "v_ref": 50.0, "z_th_jc": [(0.15, 2e-4), (0.35, 5e-3)]}


def _embedded_equals_builtin(p: dict) -> None:
    (rec,) = [c for c in p["components"]["parts"] if c["id"] == "example-user-si-100v"]
    e = rec["electrical"]
    for k in ("r_ds_on_25", "r_ds_on_tc", "e_on_ref", "e_off_ref", "i_ref", "v_ref"):
        assert e[k] == EXAMPLE_SI_100V[k], (k, e[k])
    z = [(x["r"], x["tau"]) for x in rec["z_th_jc"]["elements"]]
    assert z == EXAMPLE_SI_100V["z_th_jc"], z


def _device(i2_rms: float, e_sw: float, f_sw: float, t_a: float, r_ca: float) -> dict:
    d = EXAMPLE_SI_100V
    r = sum(x for x, _ in d["z_th_jc"]) + r_ca
    a = d["r_ds_on_tc"]
    p_c0 = i2_rms * d["r_ds_on_25"]
    p_sw = f_sw * e_sw
    assert r * p_c0 * a < 1.0  # no thermal runaway
    t_j = (t_a + r * (p_sw + p_c0 * (1 - 25 * a))) / (1 - r * p_c0 * a)
    return {"conduction_w": p_c0 * (1 + a * (t_j - 25)), "switching_w": p_sw, "reverse_recovery_w": 0.0,
            "t_j_c": t_j}


def compute(inp: dict) -> dict:
    p = inp["project"]
    _embedded_equals_builtin(p)
    op = p["study"]["operating_point"]
    v_in, v_out, i, d_i, f = op["v_in"], op["v_out"], op["i_out"], op["i_ripple"], op["f_sw"]
    t_a = p["thermal"]["t_ambient"]
    r_ca = {x["part"]: x["r_case_ambient"] for x in p["thermal"]["devices"]}
    duty = v_out / v_in
    i2_l = i * i + d_i * d_i / 12  # mean square of the CCM triangle
    i_pk, i_val = i + d_i / 2, i - d_i / 2
    assert i_val > 0  # CCM, HS hard turn-on at the valley and turn-off at the peak, LS ZVS
    d = EXAMPLE_SI_100V
    e_hs = (d["e_off_ref"] * i_pk + d["e_on_ref"] * i_val) / d["i_ref"] * v_in / d["v_ref"]
    hs = _device(duty * i2_l, e_hs, f, t_a, r_ca["high_side"])
    ls = _device((1 - duty) * i2_l, 0.0, f, t_a, r_ca["low_side"])
    total = sum(x["conduction_w"] + x["switching_w"] for x in (hs, ls))
    p_out = v_out * i
    return {"devices": [hs, ls], "total_loss_w": total, "efficiency": p_out / (p_out + total)}


if __name__ == "__main__":
    case = oracle_util.load_case(__file__)
    file = json.loads((REF.parents[1] / "examples" / "projects" / "user-component.jouleon").read_text(encoding="utf-8"))
    assert case["input"]["project"] == file, "case.json and the example file differ"
    # Closed form throughout (no quadrature, no iteration): 1e-12 relative.
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=1e-15)
