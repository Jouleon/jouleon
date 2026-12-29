#!/usr/bin/env python3
"""Oracle for the exact steady state of the CLLC and the bidirectional CLL with the on-resistance
of the switches (mode 1 since jouleon-core 3.16.0, ``topology::resonant_exact``).

Cases: ``topology/cllc-exact``, ``topology/bidirectional-cll-exact`` and
``topology/bidirectional-cll-exact-reverse``.

The circuit is that of ``v23_resonant_lib`` with a resistance in every bridge (two switches in
series, 2·R_DS(on)). It is written here in currents and flux linkages, not in the state equations of
the kernel: λ_d = (L_d + L_m)·i_d − L_m·i_r and λ_r = L_m·i_d − (L_m + L_r)·i_r, so that
λ_d' = s·V_d − R_d·i_d − v_d and λ_r' = v_r + R_r·i_r + ρ·V_r.

Routes: (a) event-driven matrix exponential and Newton shooting (``v23_common.PiecewiseLti``) with
Simpson averages; (b) without resistance the result equals ``v23_resonant_lib`` (checked for the
CLLC and the CLL); (c) RK4 of the flux equations over the half period returns −x(0); (d) power
balance P_d = P_r + R_d·I_d² + R_r·I_r². NumPy only.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import PiecewiseLti, assert_close, check_cases, load_case  # noqa: E402
from v23_resonant_lib import Cll, Cllc, _integrate_pieces  # noqa: E402

REL, ABS = 1e-9, 1e-9


class Tank:
    """States [i_d, v_d, i_r, v_r], all referred to the primary; mode ρ ∈ {−1, 0, +1}."""

    def __init__(self, v_d, v_r, l_d, k_d, l_r, k_r, l_m, r_d, r_r, f):
        # k = 1/C (0 without a series capacitor)
        self.v_d, self.v_r, self.f = v_d, v_r, f
        self.l_d, self.k_d, self.l_r, self.k_r, self.l_m = l_d, k_d, l_r, k_r, l_m
        self.r_d, self.r_r = r_d, r_r
        self.sim = PiecewiseLti(self.rhs, self.guard, self.next_mode, 0.5 / f)

    def rhs(self, rho, drive):
        a, b = np.zeros((4, 4)), np.zeros(4)
        a[1, 0] = self.k_d
        if rho == 0:
            l = self.l_d + self.l_m
            a[0, 0], a[0, 1], b[0] = -self.r_d / l, -1 / l, drive * self.v_d / l
            return a, b
        a[3, 2] = self.k_r
        flux = np.array([[self.l_d + self.l_m, -self.l_m], [self.l_m, -(self.l_m + self.l_r)]])
        dflux = np.array([[-self.r_d, -1.0, 0.0, 0.0], [0.0, 0.0, self.r_r, 1.0]])
        rows = np.linalg.solve(flux, dflux)
        src = np.linalg.solve(flux, np.array([drive * self.v_d, rho * self.v_r]))
        a[0], a[2] = rows[0], rows[1]
        b[0], b[2] = src
        return a, b

    def v_open(self, drive, x):
        didt = (drive * self.v_d - self.r_d * x[0] - x[1]) / (self.l_d + self.l_m)
        return self.l_m * didt - x[3]

    def guard(self, rho, drive, x):
        if rho == 0:
            return self.v_r**2 - self.v_open(drive, x) ** 2
        return rho * x[2]

    def next_mode(self, rho, drive, x):
        eps = 1e-12 * max(1.0, abs(x[0]))
        if abs(x[2]) > eps:
            return 1 if x[2] > 0 else -1
        v = self.v_open(drive, x)
        return 0 if abs(v) < self.v_r else (1 if v > 0 else -1)

    def solve(self):
        x, mode = np.zeros(4), 0
        for k in range(600):
            x, mode, _ = self.sim.half_period(x, mode, +1 if k % 2 == 0 else -1)
        x0 = self.sim.shoot(x)
        x_end, _, pieces = self.sim.half_period(x0, None, +1, record=True)
        scale = np.max(np.abs(x0))
        assert np.max(np.abs(x_end + x0)) < 1e-9 * scale, "shooting residual"
        fns = [
            lambda x, r: x[0],
            lambda x, r: x[0] ** 2,
            lambda x, r: x[2] ** 2,
            lambda x, r: (x[0] - x[2]) ** 2,
            lambda x, r: r * x[2],
        ]
        i_d, i_d2, i_r2, i_m2, i_rect = _integrate_pieces(self.sim, pieces, fns) * 2 * self.f
        p_d, p_r = self.v_d * i_d, self.v_r * i_rect
        assert_close("power balance", p_d, p_r + self.r_d * i_d2 + self.r_r * i_r2, 1e-9)
        self.check_rk4(x0)
        return {
            "x0": x0,
            "p_d": p_d,
            "p_r": p_r,
            "i_d": math.sqrt(i_d2),
            "i_r": math.sqrt(i_r2),
            "i_m": math.sqrt(i_m2),
        }

    def check_rk4(self, x0, steps=40_000):
        """RK4 with the mode chosen per step; the error at a mode change is O(h)."""
        h, x = 0.5 / self.f / steps, np.array(x0)
        mode = self.next_mode(None, +1, x)
        ab = {m: self.rhs(m, +1) for m in (-1, 0, 1)}
        for _ in range(steps):
            a, b = ab[mode]
            k1 = a @ x + b
            k2 = a @ (x + h / 2 * k1) + b
            k3 = a @ (x + h / 2 * k2) + b
            k4 = a @ (x + h * k3) + b
            x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            if self.guard(mode, +1, x) < 0:
                if mode != 0:
                    x[2] = 0.0
                    mode = self.next_mode(mode, +1, x)
                else:
                    mode = 1 if self.v_open(+1, x) > 0 else -1
        for k, (y, y0) in enumerate(zip(x, x0)):
            size = max(abs(x0[k % 2]), abs(x0[k % 2 + 2]))
            assert abs(y + y0) < 1e-3 * size, f"RK4 state {k}: {y} vs {-y0}"


def tank(inp, cllc, r_1, r_2):
    n = inp["n"]
    if cllc:
        one = (inp["l_r1"], 1 / inp["c_r1"])
        two = (n * n * inp["l_r2"], n * n / inp["c_r2"])
        l_m = inp["l_m"]
    else:
        one, two, l_m = (inp["l_s"], 1 / inp["c_s"]), (0.0, 0.0), inp["l_p"]
    v_1, v_2 = inp["v_in"], n * inp["v_out"]
    if inp.get("direction", "forward") == "forward":
        return Tank(v_1, v_2, *one, *two, l_m, r_1, n * n * r_2, inp["f_sw"])
    return Tank(v_2, v_1, *two, *one, l_m, n * n * r_2, r_1, inp["f_sw"])


def result(inp, cllc):
    """Tool-shaped result of `cllc_losses` / `bidirectional_cll_losses`."""

    def r_on(d):
        return d["r_ds_on_25"] * (1 + d["r_ds_on_tc"] * (inp["t_j"] - 25.0))

    n, r1, r2 = inp["n"], r_on(inp["primary_device"]), r_on(inp["secondary_device"])
    forward = inp.get("direction", "forward") == "forward"
    s = tank(inp, cllc, 2 * r1, 2 * r2).solve()
    i_1, i_2 = (s["i_d"], n * s["i_r"]) if forward else (s["i_r"], n * s["i_d"])
    p_1, p_2 = (s["p_d"], s["p_r"]) if forward else (-s["p_r"], -s["p_d"])
    i_on = s["x0"][0] * (1.0 if forward else n)
    drive, v = (
        (inp["primary_device"], inp["v_in"])
        if forward
        else (inp["secondary_device"], inp["v_out"])
    )
    e = drive["e_off_ref"] * max(-i_on, 0) + drive["e_on_ref"] * max(i_on, 0)
    p_sw = inp["f_sw"] * e / drive["i_ref"] * v / drive["v_ref"]
    cond_1, cond_2 = i_1**2 / 2 * r1, i_2**2 / 2 * r2
    tank_key, sec_key = (
        ("primary_tank_rms_a", "secondary_tank_rms_a")
        if cllc
        else ("tank_rms_a", "transformer_secondary_rms_a")
    )

    def bridge(i, cond, driving):
        return {
            "a_upper": {
                "i_rms_a": i / math.sqrt(2),
                "i_on_a": i_on if driving else 0.0,
                "conduction_w": cond,
                "switching_w": p_sw if driving else 0.0,
            }
        }

    return {
        "p_out_w": p_2,
        "i_out_a": p_2 / inp["v_out"],
        "i_in_avg_a": p_1 / inp["v_in"],
        tank_key: i_1,
        sec_key: i_2,
        "magnetizing_rms_a": s["i_m"],
        "primary": bridge(i_1, cond_1, forward),
        "secondary": bridge(i_2, cond_2, not forward),
        "total_w": 4 * (cond_1 + cond_2 + p_sw),
    }


def check_against_v23():
    """Without resistance: the exact models of v23_resonant_lib."""
    a = dict(v_in=400.0, v_out=380.0, n=1.0, l_r1=3e-5, c_r1=3.75e-8, l_r2=3e-5, c_r2=3.75e-8, l_m=1.5e-4, f_sw=140e3)
    b = dict(v_in=450.0, v_out=36.0, n=12.5, c_s=7.5e-9, l_s=1.72e-4, l_p=1.72e-4, f_sw=102e3)
    for inp, cllc in ((a, True), (b, False)):
        s = tank(inp, cllc, 0.0, 0.0).solve()
        if cllc:
            m = Cllc(400.0, 380.0, 1.0, 3e-5, 3.75e-8, 3e-5, 3.75e-8, 1.5e-4, 140e3)
            guess = np.array([s["x0"][0], s["x0"][1], s["x0"][2], s["x0"][3]])
            i_1 = "primary_tank_rms_a"
        else:
            m = Cll(450.0, 36.0, 12.5, 1.72e-4, 7.5e-9, 1.72e-4, 102e3)
            guess = np.array([s["x0"][0], s["x0"][1], s["x0"][0] - s["x0"][2]])
            i_1 = "tank_rms_a"
        e = m.steady_state(guess)
        assert_close("P without resistance", s["p_r"], e["p_out_w"], 1e-8)
        assert_close("I_1 without resistance", s["i_d"], e[i_1], 1e-8)


CASES = {
    "topology/cllc-exact": True,
    "topology/bidirectional-cll-exact": False,
    "topology/bidirectional-cll-exact-reverse": False,
}


def main() -> int:
    check_against_v23()
    results = {c: result(load_case(c)["input"], cllc) for c, cllc in CASES.items()}
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
