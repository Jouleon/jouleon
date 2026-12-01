#!/usr/bin/env python3
"""Oracle for examples/buck-drive-cycle-mission: simulation mode 4 of
examples/projects/buck-drive-cycle.jouleon (10-min drive cycle, shared heat sink), evaluated
independently with a quasi-static junction model and scipy solve_ivp.

Model:
- losses per switch at junction temperature T (buck_oracle closed forms, checked against
  buck_oracle.compute at one point): HS P = R(T)·D·(I² + ΔI²/12) + f·(E_on·(I − ΔI/2) +
  E_off·(I + ΔI/2))·V_in/(I_ref·V_ref), LS P = R(T)·(1 − D)·(I² + ΔI²/12) (ZVS),
  R(T) = R_25·(1 + α·(T − 25 °C)), I = load_current(t), ΔI = 4 A fixed (CCM: I − ΔI/2 ≥ 3 A);
- junction quasi-static on the sink: T_k = T_s + (R_th,jc + R_cs)·P_k(T_k), solved exactly
  (P_k affine in T_k). Justification: the Z_th,jc time constants (0.2 ms, 5 ms) are 100× below
  the step h = 0.5 s, so the junction nodes settle within every step (residue e^(−100));
- heat sink: C_s·dT_s/dt = ΣP_k − (T_s − T_a(t))/R_sa, T_s(0) = T_a(0), solve_ivp (DOP853,
  rtol 1e-11, breakpoints at the profile rows), load_current and T_a linear in time.
The tool samples T_j at step ends with the operating point of the step midpoint (time grid of
core::mission): the oracle evaluates T_j(t_n) = junction(T_s(t_n), I(t_n − h/2)). Energy:
∫P dt by quadrature of the continuous solution. No Jouleon.

Usage: python3 tests/reference/examples/buck-drive-cycle-mission/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref), str(_ref / "examples")]
import buck_oracle  # noqa: E402
import examples_oracle as eo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    p = inp["project"]
    assert p == eo.project_file("buck-drive-cycle.jouleon"), "input and the example file differ"
    s, op, th, lp = p["study"], p["study"]["operating_point"], p["thermal"], p["load_profile"]
    assert lp["channels"] == ["load_current", "ambient_temperature"] and lp["interpolation"] == "linear"
    assert lp["repeat"] == 1 and th["type"] == "shared_heatsink"
    lib = {q["id"]: q["library_id"] for q in p["parts"]}
    part = buck_oracle.PARTS[lib[s["high_side"]]]
    assert lib[s["low_side"]] == lib[s["high_side"]]
    mounts = {d["part"]: d for d in th["devices"]}
    r_path = [part["r_th_jc"] + mounts[s[k]]["r_case_sink"] for k in ("high_side", "low_side")]
    v_in, v_out, d_i, f = op["v_in"], op["v_out"], op["i_ripple"], op["f_sw"]
    duty = v_out / v_in
    times = np.array(lp["time"])
    vals = np.array(lp["values"])

    def i_of(t):
        return float(np.interp(t, times, vals[:, 0]))

    def ta_of(t):
        return float(np.interp(t, times, vals[:, 1]))

    def coeffs(i):
        """P_k = A_k + B_k·(T_k − 25 °C) for HS, LS."""
        ms = i * i + d_i * d_i / 12
        sw = f * (part["e_on"] * (i - d_i / 2) + part["e_off"] * (i + d_i / 2)) * v_in / (part["i_ref"] * part["v_ref"])
        c_hs, c_ls = part["r_25"] * duty * ms, part["r_25"] * (1 - duty) * ms
        return [(c_hs + sw, c_hs * part["alpha"]), (c_ls, c_ls * part["alpha"])]

    def junctions(t_s, i):
        out = []
        for (a, b), r in zip(coeffs(i), r_path):
            t = (t_s + r * (a - 25 * b)) / (1 - r * b)
            out.append((t, a + b * (t - 25)))
        return out

    # Self-check of the loss closed form against the shared buck oracle at one point.
    chk = buck_oracle.compute({"v_in": v_in, "v_out": v_out, "i_out": 17.0, "i_ripple": d_i, "f_sw": f,
                               "high_side": lib[s["high_side"]], "low_side": lib[s["low_side"]],
                               "t_ambient": 50.0, "r_th_case_ambient": 1.0})
    for k, side in enumerate(("high_side", "low_side")):
        a, b = coeffs(17.0)[k]
        t = chk[side]["t_j_c"]
        want = chk[side]["conduction_w"] + chk[side]["switching_w"]
        assert abs(a + b * (t - 25) - want) < 1e-12 * want, side

    c_s, r_sa = lp["c_sink"], th["r_sink_ambient"]

    def rhs(t, y):
        j = junctions(y[0], i_of(t))
        return [(j[0][1] + j[1][1] - (y[0] - ta_of(t)) / r_sa) / c_s,
                j[0][1], j[1][1]]

    t_end, h = times[-1] - times[0], lp["h_max"]
    n_steps = round(t_end / h)
    assert abs(n_steps * h - t_end) < 1e-9 and all(abs(x / h - round(x / h)) < 1e-9 for x in times)
    t_eval = np.arange(n_steps + 1) * h
    y = [ta_of(0.0), 0.0, 0.0]
    ts, es = [y[0]], None
    sol_ts = [y[0]]
    for a, b in zip(times[:-1], times[1:]):  # integrate segment by segment (kinks of the profile)
        pts = t_eval[(t_eval > a + 1e-12) & (t_eval <= b + 1e-12)]
        sol = integrate.solve_ivp(rhs, (a, b), y, method="DOP853", rtol=1e-11, atol=1e-11, t_eval=pts)
        sol_ts.extend(sol.y[0])
        y = sol.y[:, -1]
    energy = [y[1], y[2]]
    t_s = np.array(sol_ts)
    # Junctions at the step ends with the step-midpoint operating point (t = 0: ambient).
    t_j = [[ta_of(0.0)], [ta_of(0.0)]]
    for n in range(1, n_steps + 1):
        j = junctions(t_s[n], i_of(t_eval[n] - h / 2))
        t_j[0].append(j[0][0])
        t_j[1].append(j[1][0])
    # Bias of the explicit coupling (losses at the step-start T_j, held over the step): the
    # loss of step n is evaluated (h/2)·dT_j/dt too early, δE_k ≈ −h·Σ_n B_k·(T_n − T_(n−1))/2.
    # Its total-variation bound sets the energy tolerance (README).
    for k in range(2):
        bound = sum(coeffs(i_of(t_eval[n] - h / 2))[k][1] * abs(t_j[k][n] - t_j[k][n - 1])
                    for n in range(2, n_steps + 1)) * h / 2
        print(f"  explicit-coupling energy bias bound, switch {k}: {bound:.3g} J ({bound / energy[k]:.2e} relative)")
    every = lp["record_every"]
    rec = list(range(0, n_steps + 1, every))
    if rec[-1] != n_steps:
        rec.append(n_steps)
    # Shaped like the load_profile_simulate result (max_points above the sample count, so the
    # series hold every recorded sample).
    return {"series": {"t_j_c": [[t_j[k][n] for n in rec] for k in range(2)]},
            "devices": [{"t_j_max_c": max(t_j[k]), "energy_j": energy[k]} for k in range(2)],
            "derived": {"t_sink_end_c": float(t_s[-1])}}


if __name__ == "__main__":
    # solve_ivp at rtol 1e-11 and exact junction solves; the stored values are this model's.
    oracle_util.run(__file__, compute, rel_tol=1e-8, abs_tol=1e-9)
