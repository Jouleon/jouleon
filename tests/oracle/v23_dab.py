#!/usr/bin/env python3
"""Oracle for the dual-active-bridge reference cases (V23-VER-02, #239; model V23-CORE-03, #235).

Cases: ``topology/dab-sps-matched``, ``topology/dab-sps-light-load-zvs-loss``,
``topology/dab-sps-reverse-power``, ``topology/dab-sps-zvs-boundary``. Single phase shift, both
bridges at 50 % duty without dead time, series inductance L_s referred to the primary, ideal transformer N_p:N_s (n = N_p/N_s, so
the secondary voltage referred to the primary is n·V_2 and the secondary current is n·i_L).

Routes:

1. closed forms in θ = ω·t over one half period (Kheraluwala, Gascoigne, Divan, Baumann,
   IEEE Trans. Ind. Appl. 28(6), 1992: P = n·V_1·V_2·φ·(π − |φ|)/(2π²·f·L); switching
   currents as in Krismer, PhD thesis ETH Zürich 2010, ch. 2):
   i(0) = −(V_1·π − n·V_2·(π − 2|φ|))/(2ωL)   (primary bridge steps to +V_1),
   i_s = (n·V_2·π − V_1·(π − 2|φ|))/(2ωL)      (secondary bridge steps to +n·V_2);
2. numerical: v_L(θ) = v_p(θ) − v_s(θ) of the two ideal square waves on a fine grid, i_L by
   cumulative integration with the half-wave condition i(π) = −i(0), RMS / power by
   trapezoidal quadrature, switching currents read from the waveform.

Switch currents in the drain → source direction (proposal, tests/reference/topology/README.md):
primary switches carry ±i_L, secondary switches ∓n·i_L; ZVS turn-on ⇔ i_on ≤ 0.
Standard library and NumPy only; never imports Jouleon.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case, pwl_rms  # noqa: E402

REL, ABS = 1e-9, 1e-12
CASES = (
    "topology/dab-sps-matched",
    "topology/dab-sps-light-load-zvs-loss",
    "topology/dab-sps-reverse-power",
    "topology/dab-sps-zvs-boundary",
)


def closed(inp: dict) -> dict:
    v1, v2, n, l, phi, f = (inp[k] for k in ("v_in", "v_out", "n", "l_s", "phase_shift", "f_sw"))
    w = 2 * math.pi * f
    x = w * l
    v2r = n * v2
    psi = abs(phi)
    p = v1 * v2r * phi * (math.pi - psi) / (2 * math.pi**2 * f * l)
    i0 = -(v1 * math.pi - v2r * (math.pi - 2 * psi)) / (2 * x)
    i_s = (v2r * math.pi - v1 * (math.pi - 2 * psi)) / (2 * x)
    # Breakpoints over [0, π]: for φ ≥ 0 the secondary steps up at θ = φ (current i_s);
    # for φ < 0 it stepped up at θ = −|φ| and steps down at θ = π − |φ| (current −i_s).
    if phi >= 0:
        th, ys = [0.0, phi, math.pi], [i0, i_s, -i0]
    else:
        th, ys = [0.0, math.pi - psi, math.pi], [i0, -i_s, -i0]
    i_rms = pwl_rms(th, ys)
    i_peak = max(abs(i0), abs(i_s))
    r1 = inp["primary_device"]["r_ds_on_25"]
    r2 = inp["secondary_device"]["r_ds_on_25"]

    def p_sw(dev: dict, i_on: float, v: float) -> float:
        """Switching loss of one switch (W) with linear energy scaling E·(I/I_ref)·(V/V_ref):
        hard turn-on when i_on > 0 (drain → source), hard turn-off when i_off = −i_on > 0
        (inductive clamped switching, Erickson & Maksimović, 3rd ed., ch. 4); each switch
        turns on and off once a period. Only used where the commutated current is 0, so the
        result does not depend on the scaling law."""
        e = dev["e_on_ref"] * max(i_on, 0.0) + dev["e_off_ref"] * max(-i_on, 0.0)
        return f * e / dev["i_ref"] * v / dev["v_ref"]

    assert inp["primary_device"]["r_ds_on_tc"] == 0.0 and inp["secondary_device"]["r_ds_on_tc"] == 0.0
    sw1 = {
        "i_avg_a": p / (2 * v1),
        "i_rms_a": i_rms / math.sqrt(2),
        "i_on_a": i0,
        "i_off_a": -i0,
        "conduction_w": i_rms**2 / 2 * r1,
        "switching_w": p_sw(inp["primary_device"], i0, v1),
    }
    sw2 = {
        "i_avg_a": -p / (2 * v2),
        "i_rms_a": n * i_rms / math.sqrt(2),
        "i_on_a": -n * i_s,
        "i_off_a": n * i_s,
        "conduction_w": (n * i_rms) ** 2 / 2 * r2,
        "switching_w": p_sw(inp["secondary_device"], -n * i_s, v2),
    }
    return {
        "power_w": p,
        "i_in_avg_a": p / v1,
        "i_out_avg_a": p / v2,
        "i_l_rms_a": i_rms,
        "i_l_peak_a": i_peak,
        "transformer_secondary_rms_a": n * i_rms,
        "primary": {pos: dict(sw1) for pos in ("a_upper", "a_lower", "b_upper", "b_lower")},
        "secondary": {pos: dict(sw2) for pos in ("a_upper", "a_lower", "b_upper", "b_lower")},
    }


def numeric(inp: dict, n_grid: int = 400_000) -> dict:
    v1, v2, n, l, phi, f = (inp[k] for k in ("v_in", "v_out", "n", "l_s", "phase_shift", "f_sw"))
    w = 2 * math.pi * f
    th = np.linspace(0.0, 2 * math.pi, n_grid + 1)

    def square(x):
        return np.where(np.mod(x, 2 * math.pi) < math.pi, 1.0, -1.0)

    # Exact cell integrals of the piecewise-constant v_L (both edges inside the grid are split):
    # integrate the square waves analytically per cell via their antiderivative (a triangle).
    def tri(x):  # antiderivative of square(x): ∫_0^x square = triangle wave
        xm = np.mod(x, 2 * math.pi)
        return np.where(xm < math.pi, xm, 2 * math.pi - xm)

    vp_int = v1 * (tri(th[1:]) - tri(th[:-1]))
    vs_int = n * v2 * (tri(th[1:] - phi) - tri(th[:-1] - phi))
    di = (vp_int - vs_int) / (w * l)
    i = np.concatenate(([0.0], np.cumsum(di)))
    half = n_grid // 2
    i = i - i[half] / 2  # half-wave symmetry: i(π) = −i(0)
    vp = v1 * square(0.5 * (th[1:] + th[:-1]))
    im = 0.5 * (i[1:] + i[:-1])
    dth = th[1:] - th[:-1]
    p = float(np.sum(vp * im * dth) / (2 * math.pi))
    # RMS of a piecewise-linear waveform from its samples (exact per cell).
    ms = float(np.sum(dth * (i[:-1] ** 2 + i[:-1] * i[1:] + i[1:] ** 2) / 3) / (2 * math.pi))
    # Current at the secondary edge θ_s = φ mod 2π: last grid value before it plus the exact
    # integral of v_L from that grid point to θ_s (the edge need not lie on the grid).
    th_s = phi % (2 * math.pi)
    k = int(np.searchsorted(th, th_s, side="right")) - 1
    extra = (v1 * (tri(th_s) - tri(th[k])) - n * v2 * (tri(th_s - phi) - tri(th[k] - phi))) / (w * l)
    return {"power_w": p, "i_l_rms_a": math.sqrt(ms), "i0": float(i[0]), "i_s": float(i[k] + extra)}


def main() -> int:
    results = {}
    for cid in CASES:
        inp = load_case(cid)["input"]
        c = closed(inp)
        nu = numeric(inp)
        # The grid places both square-wave edges exactly (analytic cell integrals), so the
        # numerical route is exact up to the midpoint rule for the power (O(h²) ≈ 1e-10).
        assert_close("power", nu["power_w"], c["power_w"], 1e-8)
        assert_close("rms", nu["i_l_rms_a"], c["i_l_rms_a"], 1e-9)
        assert_close("i(0)", nu["i0"], c["primary"]["a_upper"]["i_on_a"], 1e-9, 1e-9)
        assert_close("i_s", nu["i_s"], -c["secondary"]["a_upper"]["i_on_a"] / inp["n"], 1e-9, 1e-9)
        results[cid] = c
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
