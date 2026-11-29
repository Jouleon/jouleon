#!/usr/bin/env python3
"""Oracle for topology/b6-shared-heatsink-tc: B6 on one heat sink, temperature-dependent device.

Route (independent of Jouleon):
- Device data: the values of the library record `example-igbt-1200v-100a`, typed in below
  from crates/jouleon-library/src/lib.rs (`builtin_igbts`), with the model equations of the
  README (linear on-state with TC, SEMIKRON-type energy scaling).
- Losses of every device at its own junction temperature by numerical integration over one
  output period (scipy.integrate.quad): conduction from the local duty cycle, switching from
  E(i(θ), V_dc, T_j) at every switching instant of the conducting half wave (no half-wave
  Gamma-function factor, no equivalent current).
- Electro-thermal steady state: the 12 junction temperatures solved as a root of
  T_j − T_a − Z·P(T_j) = 0 with scipy.optimize.root (hybrid Powell method, accepted at a residual < 1e-10 K),
  where Z is the 12×12 thermal transfer matrix from a full nodal solve of the 25-node network
  (numpy), not the series/parallel closed form and not a plain fixed-point iteration.
- Sensitivity self-check: the same operating point with all temperature coefficients set to 0
  must differ from the result by far more than the case tolerance.

Usage: python3 tests/reference/topology/b6-shared-heatsink-tc/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate, optimize

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

TWO_PI = 2.0 * math.pi
OPTS = dict(epsabs=1e-14, epsrel=1e-13, limit=400)

# Library record example-igbt-1200v-100a (generic example values, not a datasheet).
DEVICE = {
    "igbt": {
        "t_ref": 25.0, "v0": 0.8, "v0_tc": -1e-3, "r": 0.010, "r_tc": 0.004,
        "e_ref": 2e-3 + 3e-3,  # E_on + E_off at the test point, J (same scaling law for both)
        "i_ref": 100.0, "v_ref": 600.0, "t_e_ref": 125.0, "k_i": 1.0, "k_v": 1.4, "tc_e": 0.003,
    },
    "diode": {
        "t_ref": 25.0, "v0": 1.0, "v0_tc": -2e-3, "r": 0.008, "r_tc": 0.002,
        "e_ref": 1e-3,
        "i_ref": 100.0, "v_ref": 600.0, "t_e_ref": 125.0, "k_i": 0.6, "k_v": 0.6, "tc_e": 0.006,
    },
}


def device_losses(inp: dict, dev: dict, upper_switch: bool, t_j: float) -> tuple[float, float]:
    """(conduction, switching) in W of one IGBT (upper_switch=True) or one diode at t_j in °C."""
    v_dc, i_pk, m = float(inp["v_dc"]), float(inp["i_peak"]), float(inp["m"])
    phi = math.acos(float(inp["cos_phi"]))
    f_sw = float(inp["f_sw"])
    v0 = dev["v0"] + dev["v0_tc"] * (t_j - dev["t_ref"])
    r = dev["r"] * (1.0 + dev["r_tc"] * (t_j - dev["t_ref"]))
    k_t = 1.0 + dev["tc_e"] * (t_j - dev["t_e_ref"])
    e_v = (v_dc / dev["v_ref"]) ** dev["k_v"]

    def d(th):  # duty of the upper IGBT
        return 0.5 * (1.0 + m * math.sin(th))

    def i(th):  # phase current (> 0 on [φ, φ + π])
        return i_pk * math.sin(th - phi)

    # Upper IGBT conducts i > 0 during d, lower diode conducts i > 0 during 1 - d; the other
    # two devices of the leg are the mirror image (same averages).
    duty = d if upper_switch else (lambda th: 1.0 - d(th))
    lo, hi = phi, phi + math.pi

    def avg(f):
        return integrate.quad(f, lo, hi, **OPTS)[0] / TWO_PI

    p_cond = avg(lambda th: duty(th) * (v0 * i(th) + r * i(th) ** 2))
    p_sw = f_sw * avg(lambda th: dev["e_ref"] * (max(i(th), 0.0) / dev["i_ref"]) ** dev["k_i"] * e_v * k_t)
    return p_cond, p_sw


def transfer_matrix(inp: dict) -> np.ndarray:
    """Z (K/W, 12×12): junction temperature rises for 1 W into each junction, nodal solve."""
    n = 12
    paths = [inp["igbt_thermal"]] * 6 + [inp["diode_thermal"]] * 6
    g = np.zeros((2 * n + 1, 2 * n + 1))

    def conductance(a, b, r):
        g[a, a] += 1 / r
        if b is not None:
            g[b, b] += 1 / r
            g[a, b] -= 1 / r
            g[b, a] -= 1 / r

    for k, p in enumerate(paths):
        conductance(k, n + k, p["r_th_jc"])
        conductance(n + k, 2 * n, p["r_th_case_sink"])
    conductance(2 * n, None, inp["r_th_sink_ambient"])
    inv = np.linalg.inv(g)
    return inv, inv[:n, :n]


def steady_state(inp: dict, device: dict) -> dict:
    n = 12
    t_a = float(inp["t_ambient"])
    inv, z = transfer_matrix(inp)

    def powers(t_j):
        out = []
        for k in range(n):
            igbt = k < 6
            c, s = device_losses(inp, device["igbt" if igbt else "diode"], igbt, t_j[k])
            out.append((c, s))
        return out

    def residual(t_j):
        p = np.array([c + s for c, s in powers(t_j)])
        return t_j - t_a - z @ p

    sol = optimize.root(residual, np.full(n, t_a + 50.0), method="hybr", tol=1e-12)
    t_j = sol.x
    # Accept on the residual itself (quadrature noise ~1e-13 W can stall the step test).
    assert np.max(np.abs(residual(t_j))) < 1e-10, (sol.message, residual(t_j))
    per = powers(t_j)
    p = np.array([c + s for c, s in per])
    rise = inv[:, :n] @ p
    t = t_a + rise
    assert np.max(np.abs(t[:n] - t_j)) < 1e-9
    # IGBTs (0..5): switching_w = E_on + E_off, reverse_recovery_w = 0; diodes (6..11): the
    # recovery loss is reverse_recovery_w (switching_w is the deprecated alias).
    devices = [
        {"conduction_w": c, "switching_w": s, "reverse_recovery_w": 0.0, "t_j_c": t[k], "t_case_c": t[n + k]}
        if k < 6
        else {"conduction_w": c, "reverse_recovery_w": s, "t_j_c": t[k], "t_case_c": t[n + k]}
        for k, (c, s) in enumerate(per)
    ]
    return {
        "total_w": float(p.sum()),
        "t_sink_c": t[2 * n],
        "devices": devices,
        "t_j_max_igbt_c": max(t[:6]),
        "t_j_max_diode_c": max(t[6:n]),
    }


def compute(inp: dict) -> dict:
    assert inp["device_id"] == "example-igbt-1200v-100a"
    out = steady_state(inp, DEVICE)
    # Sensitivity: without temperature coefficients the IGBT junction moves by more than 1 K
    # and the losses by more than 1 %, i.e. orders of magnitude beyond the case tolerance.
    no_tc = {k: {**v, "v0_tc": 0.0, "r_tc": 0.0, "tc_e": 0.0} for k, v in DEVICE.items()}
    ref = steady_state(inp, no_tc)
    assert abs(ref["devices"][0]["t_j_c"] - out["devices"][0]["t_j_c"]) > 1.0
    assert abs(ref["total_w"] / out["total_w"] - 1.0) > 0.01
    # IGBT and diode classes must differ (index swap 0..5 vs 6..11 is visible).
    assert abs(out["devices"][0]["t_j_c"] - out["devices"][6]["t_j_c"]) > 5.0
    return out


if __name__ == "__main__":
    if "--print" in sys.argv:
        import json
        case = oracle_util.load_case(__file__)
        r = compute(case["input"])
        print(json.dumps(r, indent=1, default=float))
        no_tc = {k: {**v, "v0_tc": 0.0, "r_tc": 0.0, "tc_e": 0.0} for k, v in DEVICE.items()}
        print("no TC:", json.dumps(steady_state(case["input"], no_tc)["devices"][0], default=float))
        sys.exit(0)
    # Quadrature to 1e-13 and a root solve to a residual < 1e-10 K vs. the stored values: rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
