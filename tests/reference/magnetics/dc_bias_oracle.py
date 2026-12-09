"""Independent oracle for the DC-bias cases magnetics/dc-bias-buck-* (V1-CORE-01, #169).

Standard library only, never imports Jouleon. SI units: V, A, Hz, H, T, m², m³, W.

Buck inductor in CCM (Erickson & Maksimović, Fundamentals of Power Electronics, 3rd ed.):
- volt-second balance D = V_out/V_in, ripple ΔI = (V_in − V_out)·D/(L·f_sw), so
  L = (V_in − V_out)·D/(ΔI·f_sw);
- flux linkage of a linear inductor λ = L·i = N·A_e·B, so B(t) = L·i(t)/(N·A_e):
  B_dc = L·I_out/(N·A_e) (mean current = I_out), ΔB = L·ΔI/(N·A_e) (peak to peak);
- the flux is unipolar when |B_dc| > ΔB/2 ⇔ 2·I_out/ΔI > 1. The engineering threshold of the
  model (DC_BIAS_RATIO_THRESHOLD = 1, strict) then requires the DC-bias warning, whose text
  says "core loss ignores DC bias" (jouleon-io loss_warning_message).
- CCM/DCM boundary: DCM warning when ΔI/2 > I_out (strict).

Core loss: two-segment iGSE triangle (Venkatachalam et al., IEEE COMPEL 2002, eq. (13))
P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α)), k_i = k/((2π)^(α−1)·∫_0^{2π}|cos θ|^α dθ·2^(β−α)),
∫_0^{2π}|cos θ|^α dθ = 2·√π·Γ((α+1)/2)/Γ(α/2 + 1). It does not contain B_dc (DC bias not
modelled), so both cases have the same core loss.
"""

from __future__ import annotations

import math

DC_BIAS_TEXT = "core loss ignores DC bias"


def k_i(k: float, alpha: float, beta: float) -> float:
    q = 2.0 * math.sqrt(math.pi) * math.gamma((alpha + 1) / 2) / math.gamma(alpha / 2 + 1)
    return k / ((2 * math.pi) ** (alpha - 1) * q * 2 ** (beta - alpha))


def compute(inp: dict) -> dict:
    """Tool-shaped `evaluate_project` result (inductor core loss) plus the predicted warnings."""
    p = inp["project"]
    s = p["study"]
    op, ind = s["operating_point"], s["inductor"]
    v_in, v_out, i_out = op["v_in"], op["v_out"], op["i_out"]
    d_i, f_sw = op["i_ripple"], op["f_sw"]
    n, a_e, v_e = ind["turns"], ind["a_e"], ind["v_e"]
    core = ind["core"]
    assert core["type"] == "steinmetz" and "fit_range" not in core  # no fit-range warnings
    duty = v_out / v_in
    l = (v_in - v_out) * duty / (d_i * f_sw)
    b_dc = l * i_out / (n * a_e)
    d_b = l * d_i / (n * a_e)
    p_v = k_i(core["k"], core["alpha"], core["beta"]) * d_b ** core["beta"] * f_sw ** core["alpha"] \
        * (duty ** (1 - core["alpha"]) + (1 - duty) ** (1 - core["alpha"]))
    # Exact rational ratio 2·I_out/ΔI (the inputs are exact binary numbers here): no rounding
    # decides the strict threshold.
    ratio = 2 * i_out / d_i
    warnings, details = [], []
    if d_i / 2 > i_out:
        warnings.append("CCM")
    if ratio > 1.0:
        warnings.append(DC_BIAS_TEXT)
        # Structured form (`warning_details`, #170): signed B_dc and the peak-to-peak swing ΔB.
        details.append({"code": "dc_bias_not_modelled", "b_dc_t": b_dc, "delta_b_t": d_b})
    return {
        "l_h": l,
        "b_dc_t": b_dc,
        "delta_b_t": d_b,
        "warnings": warnings,
        # The DC-bias warning belongs to the inductor and is repeated in the project's list.
        "warning_details": details,
        "inductor": {"p_core_w": p_v * v_e, "warning_details": details},
    }


def check_warnings(case: dict, computed: dict) -> None:
    """The case's expect_warnings must be exactly the oracle's prediction."""
    want = computed["warnings"]
    got = case["expect_warnings"]
    assert got == want, f"expect_warnings {got} but the oracle predicts {want}"
    print(f"  ok   L = {computed['l_h']:.6g} H, B_dc = {computed['b_dc_t']:.6g} T, "
          f"ΔB = {computed['delta_b_t']:.6g} T, warnings {want}")
