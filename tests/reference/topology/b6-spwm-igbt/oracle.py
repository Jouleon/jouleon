#!/usr/bin/env python3
"""Oracle for topology/b6-spwm-igbt: per-device IGBT and diode losses of a B6 inverter, sine PWM.

Route: numerical integration over one output period (scipy.integrate.quad) of the local
switching-period averages of one phase leg, instead of the application-note closed forms that
case.json stores (those are evaluated as a self-check).

Usage: python3 tests/reference/topology/b6-spwm-igbt/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

TWO_PI = 2.0 * math.pi
OPTS = dict(epsabs=1e-13, epsrel=1e-13, limit=400)


def compute(inp: dict) -> dict:
    v_dc, i_pk, m = float(inp["v_dc"]), float(inp["i_peak"]), float(inp["m"])
    cos_phi = float(inp["cos_phi"])
    phi = math.acos(cos_phi)
    f_sw = float(inp["f_sw"])
    dv = inp["device"]
    u_ce0, r_ce, u_f0, r_f = dv["u_ce0"], dv["r_ce"], dv["u_f0"], dv["r_f"]
    k_sw = f_sw / dv["i_ref"] * v_dc / dv["v_ref"]  # J -> W per A of switched current

    def d(th):  # duty of the upper IGBT, reference u = m·(V_dc/2)·sin θ
        return 0.5 * (1.0 + m * math.sin(th))

    def i(th):  # phase current, lagging the reference by φ
        return i_pk * math.sin(th - phi)

    # Upper IGBT carries i > 0 during d; lower diode carries i > 0 during 1 - d.
    # (Lower IGBT / upper diode are the mirror image for i < 0; same averages by symmetry.)
    lo, hi = phi, phi + math.pi  # interval with i > 0

    def avg(f):
        return integrate.quad(f, lo, hi, **OPTS)[0] / TWO_PI

    p_t_cond = avg(lambda th: d(th) * (u_ce0 * i(th) + r_ce * i(th) ** 2))
    p_d_cond = avg(lambda th: (1 - d(th)) * (u_f0 * i(th) + r_f * i(th) ** 2))
    mean_i = avg(i)
    p_t_sw = k_sw * (dv["e_on_ref"] + dv["e_off_ref"]) * mean_i
    p_d_sw = k_sw * dv["e_rec_ref"] * mean_i

    # Self-check against the application-note closed forms.
    mc = m * cos_phi
    an_t = u_ce0 * i_pk * (1 / TWO_PI + mc / 8) + r_ce * i_pk**2 * (1 / 8 + mc / (3 * math.pi))
    an_d = u_f0 * i_pk * (1 / TWO_PI - mc / 8) + r_f * i_pk**2 * (1 / 8 - mc / (3 * math.pi))
    assert math.isclose(p_t_cond, an_t, rel_tol=1e-11), (p_t_cond, an_t)
    assert math.isclose(p_d_cond, an_d, rel_tol=1e-11), (p_d_cond, an_d)
    assert math.isclose(mean_i, i_pk / math.pi, rel_tol=1e-11)

    return {
        "igbt": {"conduction_w": p_t_cond, "switching_w": p_t_sw},
        # Diode recovery loss is reported as reverse_recovery_w (switching_w is the deprecated alias).
        "diode": {"conduction_w": p_d_cond, "reverse_recovery_w": p_d_sw},
        "total_w": 6.0 * (p_t_cond + p_t_sw + p_d_cond + p_d_sw),
    }


if __name__ == "__main__":
    # Quadrature to 1e-13 vs. closed-form case values: 1e-9 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
