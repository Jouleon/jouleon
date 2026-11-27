"""First-principles model of a synchronous DC-DC half bridge for the ``topology/half-bridge-dcdc-*``
oracles. Independent of Jouleon. Reuses the example part data and the junction-temperature root
finder of ``buck_oracle``.

Circuit: MOSFET phase leg (high side from V_dc to the switch node, low side from the switch node
to 0), inductor from the switch node to an output held at V_out (voltage source / battery).
The average inductor current I is signed: I > 0 flows to the output (buck mode), I < 0 flows
from the output into the leg (boost mode). Fixed duty D = V_out / V_dc (lossless CCM; with a
bidirectional channel the leg stays in CCM for any sign of I).

Switching rule (symmetric under swapping high/low side and i -> -i), with i the inductor current
at the commutation instant, energies linear in |i| and V_dc:

- end of on-time, current I_p = I + ΔI/2 (high side off, low side on):
  I_p > 0: high-side hard turn-off E_off(I_p), low-side ZVS turn-on (0);
  I_p < 0: high-side turn-off into its own body diode (0), low-side hard turn-on E_on(|I_p|);
- end of off-time, current I_v = I − ΔI/2 (low side off, high side on):
  I_v > 0: low-side turn-off into its own body diode (0), high-side hard turn-on E_on(I_v);
  I_v < 0: low-side hard turn-off E_off(|I_v|), high-side ZVS turn-on (0).
"""

from __future__ import annotations

import math

from scipy import integrate

import buck_oracle as bo


def compute(inp: dict) -> dict:
    """Tool-shaped result of the proposed ``half_bridge_losses`` tool."""
    v_dc, v_out = float(inp["v_dc"]), float(inp["v_out"])
    i_dc, i_pp = float(inp["i_l_avg"]), float(inp.get("i_ripple", 0.0))
    f_sw, t_a = float(inp["f_sw"]), float(inp.get("t_ambient", 25.0))
    r_ca = float(inp["r_th_case_ambient"])
    hs, ls = bo.PARTS[inp["high_side"]], bo.PARTS[inp["low_side"]]

    duty = v_out / v_dc
    period = 1.0 / f_sw
    t_on = duty * period

    def sq(t: float) -> float:
        return bo._i_l(t, period, duty, i_dc, i_pp) ** 2

    opts = dict(epsabs=1e-13, epsrel=1e-13, limit=200)
    i2_hs = integrate.quad(sq, 0.0, t_on, **opts)[0] / period
    i2_ls = integrate.quad(sq, t_on, period, **opts)[0] / period
    i2_l = i_dc**2 + i_pp**2 / 12.0
    assert math.isclose(i2_hs, duty * i2_l, rel_tol=1e-11)
    assert math.isclose(i2_ls, (1 - duty) * i2_l, rel_tol=1e-11)

    i_v = bo._i_l(0.0, period, duty, i_dc, i_pp)  # start of on-time
    i_p = i_v + i_pp  # end of on-time

    def e(dev, key, i):  # switching energy in J at current |i| and V_dc
        return dev[key] * abs(i) / dev["i_ref"] * v_dc / dev["v_ref"]

    e_hs = (e(hs, "e_off", i_p) if i_p > 0 else 0.0) + (e(hs, "e_on", i_v) if i_v > 0 else 0.0)
    e_ls = (e(ls, "e_on", i_p) if i_p < 0 else 0.0) + (e(ls, "e_off", i_v) if i_v < 0 else 0.0)

    out, total = {"duty": duty}, 0.0
    for name, dev, i2, p_sw in (("high_side", hs, i2_hs, f_sw * e_hs),
                                ("low_side", ls, i2_ls, f_sw * e_ls)):
        p_c0 = i2 * dev["r_25"]
        t_j = bo.junction_temperature(t_a, dev["r_th_jc"] + r_ca, p_sw, p_c0, dev["alpha"])
        p_c = p_c0 * (1 + dev["alpha"] * (t_j - 25.0))
        out[name] = {"i_rms_a": math.sqrt(i2), "conduction_w": p_c, "switching_w": p_sw,
                     "t_j_c": t_j}
        total += p_c + p_sw
    out["total_w"] = total
    return out
