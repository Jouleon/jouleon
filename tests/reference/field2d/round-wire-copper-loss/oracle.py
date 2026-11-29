#!/usr/bin/env python3
"""Oracle for field2d/round-wire-copper-loss: R_ac(f) sweep of a round wire coupled into the
harmonic copper loss of a buck triangle current.

Route: R'(n·f) from a numerical solution of the radial diffusion ODE (no Bessel functions,
field2d_oracle.round_wire_z_ode, checked against the Bessel form) and harmonic RMS currents
from Fourier quadrature of the waveform (checked against the closed form), instead of the
Bessel/closed-form values that case.json stores.

Usage: python3 tests/reference/field2d/round-wire-copper-loss/oracle.py  (exit 0 = agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref / "losses"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    a = inp["geometry"]["radius"]
    s = inp["materials"]["sigma"]
    assert inp["materials"]["mu_r"] == 1.0
    length = inp["length"]
    cur = inp["current"]
    assert cur["kind"] == "triangle"
    i_dc, d_i, duty, f, n_h = cur["i_dc"], cur["delta_i"], cur["duty"], cur["f"], cur["harmonics"]
    freqs = inp["frequencies"]
    # The sweep holds exactly the harmonic frequencies, so no F_R interpolation enters.
    assert all(abs(fk / (n * f) - 1) < 1e-15 for n, fk in enumerate(freqs, start=1)) and len(freqs) == n_h
    r_dc = 1 / (s * math.pi * a * a)
    points = []
    for fk in freqs:
        z = fo.round_wire_z_ode(a, s, fk)
        assert abs(z / fo.round_wire_z(a, s, fk) - 1) < 1e-10  # Bessel closed form
        assert a / fo.skin_depth(fk, s) < 10  # inside the 1 % FEM eddy-current range
        points.append({"f_hz": fk, "r_ohm_per_m": z.real, "f_r": z.real / r_dc})
    p_ac = 0.0
    for n, pt in enumerate(points, start=1):
        i_n = mo.triangle_harmonic_rms_quad(n, i_dc, d_i, duty)
        assert abs(i_n - mo.triangle_harmonic_rms(n, d_i, duty)) < 1e-12 * d_i
        p_ac += i_n**2 * pt["r_ohm_per_m"] * length
    p_dc = i_dc**2 * r_dc * length
    return {
        "r_dc_ohm_per_m": r_dc,
        "points": points,
        "winding": {"p_dc_w": p_dc, "p_ac_w": p_ac, "p_winding_w": p_dc + p_ac},
    }


if __name__ == "__main__":
    # DOP853 at rtol 1e-12 and quadrature vs. the Bessel/closed-form values: rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
