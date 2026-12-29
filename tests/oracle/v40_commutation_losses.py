#!/usr/bin/env python3
"""Oracle for the turn-on, recovery and capacitive losses of jouleon-core 4.0.0.

Cases (all under ``topology/``):

- ``boost-switching-temperature``: E(T_j) = E_ref·(1 + TC·(T_j − 25 °C)) at a fixed temperature;
- ``buck-shared-heatsink-switching-tc``: the same in the thermal feedback, a linear system in the
  junction temperatures, solved directly and by iteration;
- ``flyback-ccm-clamp-reset`` (switching loss only) and ``flyback-ccm-recovery-c-oss``: CCM with leakage,
  E_on(L), recovery of the rectifier, capacitive energy;
- ``full-bridge-psfb-recovery`` and ``full-bridge-psfb-recovery-time-domain``: recovery of the rectifier
  diodes at the inductor current that commutates.

Flyback: the four linear intervals of ``flyback-ccm-clamp-reset`` are solved as a root problem on the
sampled waveforms (volt-seconds and output charge), not with the quadratic of the README; both agree.
E_on(L): current rise i = I_ref·(t/t_ri)² of a square-law channel, t_ri = E_on,ref/(V_ref·I_ref); the leakage takes
L·di/dt of the V + L·di/dt that would drive this rise (as in ``v32_push_pull_leakage.py``). NumPy only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case, pwl_mean  # noqa: E402
from v23_full_bridge import closed as psfb  # noqa: E402


def factor(tc: float, t_j: float) -> float:
    return 1.0 + tc * (t_j - 25.0)


def energies(d: dict, i_on: float, i_off: float, v_on: float, v_off: float, t_j: float) -> tuple[float, float]:
    """Hard-switched energies in J, linear in current and voltage, temperature factor from the case."""
    e_on = d["e_on_ref"] * (i_on / d["i_ref"]) * (v_on / d["v_ref"]) * factor(d.get("e_on_tc", 0.0), t_j)
    e_off = d["e_off_ref"] * (i_off / d["i_ref"]) * (v_off / d["v_ref"]) * factor(d.get("e_off_tc", 0.0), t_j)
    return e_on, e_off


def boost(inp: dict) -> dict:
    d = 1 - inp["v_in"] / inp["v_out"]
    i_l = inp["i_out"] / (1 - d)
    i_v, i_pk = i_l - inp["i_ripple"] / 2, i_l + inp["i_ripple"] / 2
    e = energies(inp["low_side_device"], i_v, i_pk, inp["v_out"], inp["v_out"], inp["t_j"])
    return {"low_side": {"i_on_a": i_v, "i_off_a": i_pk, "switching_w": sum(e) * inp["f_sw"]},
            "high_side": {"switching_w": 0.0}}


def buck(inp: dict) -> dict:
    dev, f = inp["device"], inp["f_sw"]
    assert dev["r_ds_on_tc"] == 0.0
    i, di, d = inp["i_out"], inp["i_ripple"], inp["v_out"] / inp["v_in"]
    ms = i * i + di * di / 12
    cond = np.array([d, 1 - d]) * ms * dev["r_ds_on_25"]
    e_on, e_off = energies(dev, i - di / 2, i + di / 2, inp["v_in"], inp["v_in"], 25.0)
    r_th = np.array([inp[f"{s}_side_thermal"][k] for s in ("high", "low") for k in ("r_th_jc", "r_th_case_sink")])
    r_jc, r_cs = r_th[::2], r_th[1::2]
    r = np.diag(r_jc + r_cs) + inp["r_th_sink_ambient"]
    # P = p0 + g·(T − 25 °C), T = T_a + R·P.
    p0 = cond + np.array([(e_on + e_off) * f, 0.0])
    g = np.diag([(e_on * dev["e_on_tc"] + e_off * dev["e_off_tc"]) * f, 0.0])
    t = np.linalg.solve(np.eye(2) - r @ g, inp["t_ambient"] + r @ (p0 - g @ np.array([25.0, 25.0])))
    p = p0 + g @ (t - 25.0)
    x = np.full(2, 25.0)
    for _ in range(200):
        x = inp["t_ambient"] + r @ (p0 + g @ (x - 25.0))
    assert_close("fixed point", x[0], t[0], 1e-12)
    t_s = inp["t_ambient"] + inp["r_th_sink_ambient"] * p.sum()
    side = lambda k: {"conduction_w": cond[k], "switching_w": p[k] - cond[k], "t_j_c": t[k]}  # noqa: E731
    return {"high_side": side(0), "low_side": side(1), "total_w": p.sum(), "t_sink_c": t_s}


def flyback_currents(inp: dict) -> dict:
    """Newton on (D_eff·T, I_min): the periodic i_m and the output charge of the four intervals."""
    v_in, v_out, i_out, n, l_m, l_lk, v_cl = (
        inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_m", "l_lk", "v_clamp")
    )
    t, v_r = 1 / inp["f_sw"], n * v_out

    def wave(t_e: float, i_min: float):
        i_pk = i_min + v_in * t_e / (l_m + l_lk)
        t_c = l_lk * i_min / (v_in + v_r)  # i_p rises from 0 to the i_m at its end, I_min
        t_r = l_lk * i_pk / (v_cl - v_r)
        i_on = i_min + v_r * t_c / l_m
        ts = [0.0, t_e, t_e + t_r, t - t_c, t]
        i_m = [i_min, i_pk, i_pk - v_r * t_r / l_m, i_pk - v_r * (t - t_c - t_e) / l_m, i_pk - v_r * (t - t_e) / l_m]
        i_p = [i_min, i_pk, 0.0, 0.0, i_m[-1]]
        sec = [0.0, 0.0, n * i_m[2], n * i_m[3], 0.0]
        # On [0, t_e] the rectifier is off, i_p = i_m.
        charge = pwl_mean(ts[1:], sec[1:]) * (t - t_e) / t
        return i_m[-1] - i_min, charge - i_out, i_pk, i_on, i_p

    x = np.array([v_r / (v_in + v_r) * t, i_out / n])
    for _ in range(40):
        f = np.array(wave(*x)[:2])
        h = np.array([1e-6 * t, 1e-6])
        jac = np.array([(np.array(wave(*(x + dx))[:2]) - np.array(wave(*(x - dx))[:2])) / (2 * abs(dx).max())
                        for dx in np.diag(h)]).T
        x = x - np.linalg.solve(jac, f)
    _, _, i_pk, i_on, _ = wave(*x)
    return {"i_min": x[1], "i_pk": i_pk, "i_on": i_on}


def flyback(inp: dict) -> dict:
    c, dev, dio, f = flyback_currents(inp), inp["switch_device"], inp["rectifier_diode"], inp["f_sw"]
    v = inp["v_in"] + inp["n"] * inp["v_out"]
    e_on, e_off = energies(dev, c["i_min"], c["i_pk"], v, inp["v_in"] + inp["v_clamp"], inp["t_j"])
    # Rise time to I_min on a time grid, slope at its end 2·i/t.
    t_ri = dev["e_on_ref"] / (dev["v_ref"] * dev["i_ref"])
    grid = np.linspace(0.0, t_ri, 2_000_001)
    rise = np.interp(c["i_min"], dev["i_ref"] * (grid / t_ri) ** 2, grid)
    slope = dev["i_ref"] / t_ri * np.sqrt(c["i_min"] / dev["i_ref"])
    assert_close("current rise", c["i_min"] / rise, slope, 1e-6)
    e_on *= v / (v + inp["l_lk"] * slope)
    e_c = 0.5 * inp.get("c_oss", 0.0) * v**2
    e_rec = 0.0
    if dio.get("e_rec_ref", 0.0) > 0.0:
        e_rec = dio["e_rec_ref"] * (inp["n"] * c["i_on"] / dio["i_ref"]) * (v / inp["n"] / dio["v_ref"])
    return {"i_m_valley_a": c["i_min"], "i_m_peak_a": c["i_pk"], "i_m_turn_on_a": c["i_on"],
            "switch": {"switching_w": f * (e_on + max(e_off, e_c))}, "rectifier": {"switching_w": f * e_rec}}


def full_bridge(inp: dict) -> dict:
    out, dio = psfb(inp), inp["rectifier_diode"]
    p = inp["f_sw"] * dio["e_rec_ref"] * (out["_i0"] / dio["i_ref"]) * (inp["v_in"] / inp["n"] / dio["v_ref"])
    for d in out["rectifier"].values():
        d["switching_w"] = p
    # Positions 4 to 7 of the simulated device list are the rectifier diodes.
    out["losses"] = {"devices": [{}] * 4 + [{"switching_w": p}] * 4}
    return out


def main() -> int:
    cases = {
        "boost-switching-temperature": boost,
        "buck-shared-heatsink-switching-tc": buck,
        "flyback-ccm-recovery-c-oss": flyback,
        "full-bridge-psfb-recovery": full_bridge,
    }
    code = check_cases({f"topology/{k}": m(load_case(f"topology/{k}")["input"]) for k, m in cases.items()}, 1e-9, 1e-12)
    # The time domain has the leakage, the output ripple and real on-state voltages: tolerance of the case.
    k = "topology/full-bridge-psfb-recovery-time-domain"
    code |= check_cases({k: full_bridge(load_case(k)["input"])}, 1e-9, 1e-12)
    # The older case: this oracle only recalculates its currents and the switching loss.
    case = load_case("topology/flyback-ccm-clamp-reset")
    got = flyback(case["input"])
    want = {e["path"]: e["value"] for e in case["expected"]}
    assert_close("clamp-reset valley", got["i_m_valley_a"], want["/i_m_valley_a"], 1e-9)
    assert_close("clamp-reset peak", got["i_m_peak_a"], want["/i_m_peak_a"], 1e-9)
    assert_close("clamp-reset switching", got["switch"]["switching_w"], want["/switch/switching_w"], 1e-9)
    print("oracle topology/flyback-ccm-clamp-reset\n  ok   valley, peak and switching loss")
    return code


if __name__ == "__main__":
    sys.exit(main())
