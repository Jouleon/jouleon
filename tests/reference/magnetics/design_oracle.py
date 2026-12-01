"""Independent model of the magnetics designer (V20-CORE-02, issue #192) for the
``magnetics/design-*`` oracles. No Jouleon; NumPy/SciPy and ../losses/magnetics_oracle.py.

Sources and formulas (each written from the literature, not from Jouleon's code):

- Core constants of a rectangular-section toroid: IEC 60205:2016, C1 = 2π/(h·ln(r2/r1)),
  C2 = 2π(1/r1 − 1/r2)/(h²·ln³(r2/r1)), l_e = C1²/C2, A_e = C1/C2.
- Reluctance model (Erickson & Maksimović, Fundamentals of Power Electronics, 3rd ed., ch. 10):
  L = μ0·N²·A_e / ((l_e − l_g)/μ_r + l_g/F), the gap cut out of the core path.
- Fringing factor (McLyman, Transformer and Inductor Design Handbook, 3rd ed., ch. 8):
  F = 1 + (l_g/√A_e)·ln(2G/l_g), here evaluated in McLyman's own units (cm, cm²); the ratio
  form makes it unit-free, which the oracle confirms by evaluating it in cm.
- Flux: λ = L·i = N·A_e·B, so B̂ = L·I_peak/(N·A_e), ΔB = L·ΔI/(N·A_e).
- Core loss: iGSE closed form for a two-segment triangle (Venkatachalam 2002) with k_i from a
  quadrature of ∫|cos θ|^α dθ (magnetics_oracle.k_i).
- Winding: Dowell 1966 equivalent foil of round wire, h = (√π/2)·d, porosity η = n_l·h/h_w,
  m = number of layers; layers from ⌊h_w/d_outer⌋ turns per layer; F_R(f, T) with ρ(T) in δ;
  P_cu = R_dc(T)·(I_dc² + Σ_n I_n,rms²·F_R(n·f, T)) summed to n = 20 000 (remainder of the
  triangle series < 1e-12 of the ripple mean square).
- Temperature: McLyman 3rd ed. ch. 6, ΔT = 450·ψ^0.826 with ψ in W/cm² (used in these
  original units, so the SI coefficient 0.2235 of the code is checked, not reused); one
  temperature for core and winding; fixed point T = T_a + ΔT(P_core + P_cu(T)) by brentq.
- B_sat(T): linear interpolation of the material table, constant outside.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

_ref = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402

MU0 = mo.MU0
RHO20_CU = 1.0 / 58e6  # Ω·m (IEC 60028: 1/58 Ω·mm²/m); the project leaves rho_20 at the default
ALPHA_CU = 0.00393  # 1/K

# Library data restated as input (illustrative example values of jouleon-library, no datasheet).
MATERIALS = {
    "example-ferrite": dict(k=1.5, alpha=1.4, beta=2.5, mu_r=2000.0,
                            b_sat=[(25.0, 0.49), (100.0, 0.39)]),
    "example-powder": dict(k=50.0, alpha=1.1, beta=2.1, mu_r=60.0,
                           b_sat=[(25.0, 1.0), (100.0, 0.95)]),
}


def toroid(d_outer: float, d_inner: float, height: float) -> dict:
    """IEC 60205 effective parameters and window of a rectangular-section toroid (m, m², m³)."""
    r1, r2, h = d_inner / 2, d_outer / 2, height
    ln = math.log(r2 / r1)
    c1 = 2 * math.pi / (h * ln)
    c2 = 2 * math.pi * (1 / r1 - 1 / r2) / (h * h * ln**3)
    l_e, a_e = c1 * c1 / c2, c1 / c2
    return dict(a_e=a_e, l_e=l_e, v_e=l_e * a_e, a_w=math.pi * r1 * r1, h_w=2 * math.pi * r1,
                mlt=2 * h + 2 * (r2 - r1),
                a_surface=2 * math.pi * (r2 * r2 - r1 * r1) + 2 * math.pi * (r1 + r2) * h)


CORES = {
    # Generic EE pair of the library: A_e = 83 mm², l_e = 74 mm, A_w = 170 mm², h_w = 20 mm,
    # MLT = 56 mm, surface 50 cm² (illustrative, no datasheet).
    "example-ee-core": dict(a_e=83e-6, l_e=74e-3, v_e=83e-6 * 74e-3, a_w=170e-6, h_w=20e-3,
                            mlt=56e-3, a_surface=5.0e-3),
    # Toroid 27 × 14 × 11 mm, from the dimensions (IEC 60205), not from the library constants.
    "example-toroid": toroid(27e-3, 14e-3, 11e-3),
}


def fringing(l_g: float, a_e: float, g: float) -> float:
    """McLyman's F, evaluated in cm / cm² as printed in the handbook."""
    lg_cm, ae_cm2, g_cm = l_g * 100, a_e * 1e4, g * 100
    return 1 + lg_cm / math.sqrt(ae_cm2) * math.log(2 * g_cm / lg_cm)


def inductance(core: dict, mu_r: float, n: int, l_g: float, fr: bool) -> dict:
    f = fringing(l_g, core["a_e"], core["h_w"]) if (l_g > 0 and fr) else 1.0
    r_core = (core["l_e"] - l_g) / (MU0 * mu_r * core["a_e"])
    r_gap = l_g / (MU0 * f * core["a_e"])
    l_h = MU0 * n * n * core["a_e"] / ((core["l_e"] - l_g) / mu_r + l_g / f)
    assert abs(l_h - n * n / (r_core + r_gap)) < 1e-12 * l_h
    return {"r_core": r_core, "r_gap": r_gap, "fringing_factor": f, "l": l_h, "a_l": l_h / n**2}


def b_sat_at(table, t: float) -> float:
    if t <= table[0][0]:
        return table[0][1]
    if t >= table[-1][0]:
        return table[-1][1]
    for (t0, b0), (t1, b1) in zip(table, table[1:]):
        if t0 <= t <= t1:
            return b0 + (b1 - b0) * (t - t0) / (t1 - t0)
    raise AssertionError


def layout(core: dict, n: int, d: float, d_outer: float) -> dict:
    per_layer = min(math.floor(core["h_w"] / d_outer), n)
    assert per_layer >= 1
    layers = math.ceil(n / per_layer)
    tpl = math.ceil(n / layers)
    h = math.sqrt(math.pi) / 2 * d
    eta = tpl * h / core["h_w"]
    a_cu = math.pi * d * d / 4
    return {"layers": layers, "turns_per_layer": tpl, "porosity": eta, "thickness": h,
            "a_cu": a_cu, "r_dc_20": RHO20_CU * n * core["mlt"] / a_cu,
            "fill_cu": n * a_cu / core["a_w"], "fill_outer": n * math.pi * d_outer**2 / 4 / core["a_w"]}


def dowell_np(delta: np.ndarray, m: int) -> np.ndarray:
    """Dowell F_R for an array of Δ; above Δ = 30 the exact limits φ1 = φ2 = Δ (the neglected
    terms are O(e^(−Δ)) < 1e-13 relative), below it the closed form of magnetics_oracle."""
    d = np.asarray(delta, dtype=float)
    out = np.empty_like(d)
    big = d > 30.0
    out[big] = d[big] * (1 + 2.0 / 3.0 * (m * m - 1))
    for i in np.flatnonzero(~big):
        out[i] = mo.dowell_closed(float(d[i]), m)
    return out


def f_r(lay: dict, f, t: float):
    rho = RHO20_CU * (1 + ALPHA_CU * (t - 20.0))
    delta = math.sqrt(lay["porosity"]) * lay["thickness"] / np.sqrt(rho / (math.pi * np.asarray(f, dtype=float) * MU0))
    r = dowell_np(np.atleast_1d(delta), lay["layers"])
    return float(r[0]) if np.ndim(f) == 0 else r


N_HARM = 4000  # Σ_{n>4000} I_n²·F_R(n·f) < 1e-9 of the ripple loss (I_n² ∝ n⁻⁴, F_R ∝ √n)


def winding_loss(lay: dict, f: float, i_dc: float, d_i: float, duty: float, t: float) -> float:
    n = np.arange(1, N_HARM + 1)
    i2 = (d_i * np.abs(np.sin(np.pi * n * duty)) / (np.pi**2 * n * n * duty * (1 - duty))) ** 2 / 2
    s = i_dc**2 + float(np.sum(i2 * f_r(lay, n * f, t)))
    return lay["r_dc_20"] * (1 + ALPHA_CU * (t - 20.0)) * s


def winding_loss_64_tail(lay, f, i_dc, d_i, duty, t) -> float:
    """The truncation the code documents (64 harmonics, Parseval tail at F_R(65·f)), only to
    bound the model difference to the exact series in the case tolerance."""
    harm = [mo.triangle_harmonic_rms(k, d_i, duty) ** 2 for k in range(1, 65)]
    tail = max(d_i**2 / 12 - sum(harm), 0.0)
    s = i_dc**2 + sum(h * f_r(lay, (k + 1) * f, t) for k, h in enumerate(harm)) + tail * f_r(lay, 65 * f, t)
    return lay["r_dc_20"] * (1 + ALPHA_CU * (t - 20.0)) * s


def mclyman_t(t_a: float, p_w: float, a_surface_m2: float) -> float:
    psi_cm2 = p_w / (a_surface_m2 * 1e4)
    return t_a + 450.0 * psi_cm2**0.826


def evaluate(core: dict, mat: dict, n: int, l_g: float, fr: bool, d: float, d_outer: float,
             f: float, i_dc: float, d_i: float, duty: float, t_a: float) -> dict:
    ind = inductance(core, mat["mu_r"], n, l_g, fr)
    b_per_a = ind["l"] / (n * core["a_e"])
    d_b = b_per_a * d_i
    p_v = mo.igse_triangle_closed(mat["k"], mat["alpha"], mat["beta"], f, d_b, duty)
    p_core = p_v * core["v_e"]
    lay = layout(core, n, d, d_outer)
    t = optimize.brentq(lambda t: t - mclyman_t(t_a, p_core + winding_loss(lay, f, i_dc, d_i, duty, t),
                                                core["a_surface"]), t_a, t_a + 900, xtol=1e-12)
    p_w = winding_loss(lay, f, i_dc, d_i, duty, t)
    b_peak = b_per_a * (abs(i_dc) + d_i / 2)
    b_sat = b_sat_at(mat["b_sat"], t)
    i_rms = math.sqrt(i_dc**2 + d_i**2 / 12)
    return {
        "reluctance": ind,
        "layout": {k: lay[k] for k in ("layers", "turns_per_layer", "porosity", "a_cu", "r_dc_20",
                                        "fill_cu", "fill_outer")},
        "i_peak": abs(i_dc) + d_i / 2, "i_rms": i_rms,
        "b_peak": b_peak, "b_dc": b_per_a * i_dc, "b_ac": d_b / 2, "b_sat": b_sat,
        "saturation_margin": 1 - b_peak / b_sat, "p_v_core": p_v, "p_core": p_core,
        "p_winding": p_w, "p_total": p_core + p_w,
        "r_dc": lay["r_dc_20"] * (1 + ALPHA_CU * (t - 20.0)),
        "f_r_fundamental": f_r(lay, f, t), "j_rms": i_rms / lay["a_cu"],
        "delta_t": t - t_a, "t": t,
        "_tail_model_rel": winding_loss_64_tail(lay, f, i_dc, d_i, duty, t) / p_w - 1,
    }


def project_inputs(project: dict):
    """Design inputs of a format-8 buck project with study.inductor.design (round wire)."""
    s = project["study"]
    op, ind = s["operating_point"], s["inductor"]
    des = ind["design"]
    assert ind["core"]["type"] == "library" and des["conductor"]["type"] == "round"
    assert ind["winding"].get("alpha_t", ALPHA_CU) == ALPHA_CU and "rho_20" not in des
    assert des.get("layers") is None and des.get("porosity") is None
    mat = dict(MATERIALS[ind["core"]["material"]])
    if des.get("mu_r") is not None:
        mat["mu_r"] = des["mu_r"]
    core = CORES[des["core"]]
    duty = op["v_out"] / op["v_in"]
    d_i = op.get("i_ripple")
    if d_i is None:
        d_i = (op["v_in"] - op["v_out"]) * duty / (op["l"] * op["f_sw"])
    return dict(core=core, mat=mat, n=ind["turns"], l_g=des["gap"], fr=des["fringing"],
                d=des["conductor"]["d"], d_outer=des["conductor"]["d_outer"], f=op["f_sw"],
                i_dc=op["i_out"], d_i=d_i, duty=duty, t_a=project["thermal"]["t_ambient"])


def propose(core: dict, mat: dict, d: float, d_outer: float, fr: bool, f: float, i_dc: float,
            d_i: float, duty: float, target: dict) -> dict:
    """Turns / gap proposal of issue #192 by hand: for N = 1 … n_max, skip N whose gross fill
    exceeds the limit (and every larger N), whose ungapped L is below L_target, or whose
    largest gap min(l_e, 2·h_w) still leaves L above the target; solve the gap with
    L(l_g) = L_target (brentq); keep the design when B̂ < k_sat·B_sat(T). Candidates sorted by
    total loss. Also returns the smallest relative distance of B̂/(k·B_sat) to 1 over all N,
    so that the case is not decided by rounding."""
    cands, closest = [], math.inf
    for n in range(1, target["n_max"] + 1):
        lay = layout(core, n, d, d_outer)
        if lay["fill_outer"] > target["fill_limit"]:
            break
        if inductance(core, mat["mu_r"], n, 0.0, fr)["l"] < target["l_target"]:
            continue
        l_g = 0.0
        if target["gapped"]:
            l_max = min(core["l_e"], 2 * core["h_w"]) * (1 - 1e-9)
            if inductance(core, mat["mu_r"], n, l_max, fr)["l"] > target["l_target"]:
                continue
            l_g = optimize.brentq(lambda g: inductance(core, mat["mu_r"], n, g, fr)["l"] - target["l_target"],
                                  1e-12, l_max, xtol=1e-16, rtol=1e-15)
        r = evaluate(core, mat, n, l_g, fr, d, d_outer, f, i_dc, d_i, duty, target["t_ambient"])
        ratio = r["b_peak"] / (target["k_sat"] * r["b_sat"])
        closest = min(closest, abs(ratio - 1))
        if ratio < 1:
            cands.append({"turns": n, "l_g": l_g, "result": r})
    smallest = cands[0]["turns"] if cands else None
    cands.sort(key=lambda c: (c["result"]["p_total"], c["turns"]))
    return {"smallest_turns": smallest, "candidates": cands, "_closest_b_ratio": closest}
