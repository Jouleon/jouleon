#!/usr/bin/env python3
"""Oracle for transient/buck-mode1-vs-mode3: losses of a buck with two example-si-100v from the
mode-3 periodic steady state agree with the mode-1 ``buck_losses`` closed forms.

Two independent routes:

1. Mode 1 (the expected values): ``topology/buck_oracle.py`` (quad of the triangle waveform,
   brentq for T_j) on the equivalent ``buck_losses`` input stored in this script; it must
   reproduce case.json to 1e-9.
2. Mode 3 (what the tool will do): exact PSS of the PWL buck with R_DS(on)(T_j) in both switches,
   current sink load, switching energies at the simulated commutation currents (valley = HS
   turn-on, peak = HS turn-off, same hard/soft rule as mode 1), T_j from the period-average
   losses, iterated to a fixed point. Compared with case.json using the case tolerances.

Usage: python3 tests/reference/transient/buck-mode1-vs-mode3/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parents[1]), str(here.parents[2]), str(here.parents[2] / "topology")]
import buck_oracle as bo  # noqa: E402
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402

# Same operating point as topology/buck-48v-12v-20a-si (L chosen so that ΔI = 4 A, see README).
MODE1_INPUT = {"v_in": 48, "v_out": 12, "i_out": 20, "i_ripple": 4, "f_sw": 200e3,
               "high_side": "example-si-100v", "low_side": "example-si-100v",
               "t_ambient": 40, "r_th_case_ambient": 2.0}


def mode3(inp: dict) -> dict:
    hs, ls = bo.PARTS[inp["high_side"]], bo.PARTS[inp["low_side"]]
    t_a, r_ca, v_in, f = inp["t_ambient"], inp["r_th_case_ambient"], inp["v_in"], inp["f_sw"]
    t_hs = t_ls = t_a

    def e(dev, key, i):  # J, linear in |i| and V_in from the example datasheet point
        return dev[key] * abs(i) / dev["i_ref"] * v_in / dev["v_ref"]

    for _ in range(100):
        r_hs = hs["r_25"] * (1 + hs["alpha"] * (t_hs - 25.0))
        r_ls = ls["r_25"] * (1 + ls["alpha"] * (t_ls - 25.0))
        r = to.buck_pss(to.buck_from_input(inp, r_hs, r_ls))
        i_v, i_p = r["i_valley"], r["i_peak"]
        assert i_v > 0 and i_p > 0  # CCM, hard switching in the high side only
        p_sw_hs = f * (e(hs, "e_on", i_v) + e(hs, "e_off", i_p))
        p_c_hs, p_c_ls = r["losses"]["high_side"], r["losses"]["low_side"]
        n_hs = t_a + (hs["r_th_jc"] + r_ca) * (p_c_hs + p_sw_hs)
        n_ls = t_a + (ls["r_th_jc"] + r_ca) * p_c_ls
        done = abs(n_hs - t_hs) + abs(n_ls - t_ls) < 1e-12
        t_hs, t_ls = n_hs, n_ls
        if done:
            break
    else:
        raise RuntimeError("T_j fixed point did not converge")
    return {"losses": {
        "high_side": {"conduction_w": p_c_hs, "switching_w": p_sw_hs, "t_j_c": t_hs},
        "low_side": {"conduction_w": p_c_ls, "switching_w": 0.0, "t_j_c": t_ls},
        "total_w": p_c_hs + p_sw_hs + p_c_ls}}


def main() -> None:
    case = oracle_util.load_case(__file__)
    m1 = bo.compute(MODE1_INPUT)
    shaped = {"losses": {"high_side": m1["high_side"], "low_side": m1["low_side"],
                         "total_w": m1["total_w"]}}
    lines = oracle_util.compare(case, shaped, rel_tol=1e-9, abs_tol=1e-12)
    print("mode-1 route (buck_oracle) vs. case.json:")
    for line in lines:
        print(f"  {line}")
    if any(line.startswith("FAIL") for line in lines):
        sys.exit(1)
    d_i = (MODE1_INPUT["v_in"] - MODE1_INPUT["v_out"]) * case["input"]["duty"] / (
        case["input"]["l"] * case["input"]["f_sw"])
    assert math.isclose(d_i, MODE1_INPUT["i_ripple"], rel_tol=1e-12)
    print("mode-3 route:")
    to.run_with_case_tolerances(__file__, mode3)


if __name__ == "__main__":
    main()
