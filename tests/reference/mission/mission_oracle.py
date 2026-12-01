"""Shared closed forms for the ``mission/*`` oracles (simulation mode 4). Independent of Jouleon.

- Single RC (one Foster element R, τ) under piecewise-constant power: the exact solution of
  τ·dθ/dt = −θ + R·P(t), θ(t) = θ(t0)·e^{−(t−t0)/τ} + R·P·(1 − e^{−(t−t0)/τ}) on each interval.
- Linear RC networks (Cauer ladders): node temperatures from the matrix exponential of the
  state equation C·dT/dt = −G·T + b·T_a + P (``scipy.linalg.expm``) and, for the energy
  balance, the heat to ambient by adaptive quadrature of the same closed form.
- Rainflow counting per ASTM E1049-85 (2017) §5.4.4, written from the standard's step list
  (not from Jouleon's code); reversals by sign change of consecutive differences.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import integrate, linalg


def tool_input(inp: dict) -> dict:
    """The `simulate_mission` input (`foster` [{r_th, tau}] or `cauer` [{r_th, c_th}] with
    `scheme`, `profile`, `loss_channel`, `h_max`, `t_ambient`, `record_every`, `record_nodes`)
    in the layout the oracles were written for: `thermal` {type, elements [{r, tau} | {r, c}],
    scheme}, `profile`, `options` {h_max, t_ambient, record_every, record_nodes}. Only renames
    keys; the loss must be the first channel."""
    if "foster" in inp:
        thermal = {"type": "foster", "elements": [{"r": e["r_th"], "tau": e["tau"]} for e in inp["foster"]]}
    else:
        thermal = {"type": "cauer", "elements": [{"r": e["r_th"], "c": e["c_th"]} for e in inp["cauer"]],
                   "scheme": inp.get("scheme", "exponential")}
    assert inp.get("loss_channel", inp["profile"]["channels"][0]) == inp["profile"]["channels"][0]
    options = {"h_max": inp.get("h_max", 0.1), "t_ambient": inp.get("t_ambient", 25.0),
               "record_every": inp.get("record_every", 1), "record_nodes": inp.get("record_nodes", False)}
    return {"thermal": thermal, "profile": inp["profile"], "options": options}


def rc_rise(theta0: float, r: float, tau: float, p: float, dt: float) -> float:
    """Temperature rise in K of one RC element after ``dt`` s at constant power ``p`` W."""
    e = math.exp(-dt / tau)
    return theta0 * e + r * p * (1.0 - e)


def periodic_square_extrema(r: float, tau: float, p: float, t_on: float, period: float):
    """Periodic steady state (θ_max, θ_min) in K of one RC element under a square load
    (p for t_on, 0 for period − t_on): θ_max = P·R·(1 − e^{−t_on/τ})/(1 − e^{−T/τ}),
    θ_min = θ_max·e^{−(T − t_on)/τ}."""
    th_max = p * r * (1 - math.exp(-t_on / tau)) / (1 - math.exp(-period / tau))
    return th_max, th_max * math.exp(-(period - t_on) / tau)


def cauer_matrices(stages: list[dict]):
    """(C in J/K, G in W/K, b in W/K) of a Cauer ladder: node k has capacity c_k to the
    thermal reference, r_k between node k and k+1, the last r to ambient."""
    n = len(stages)
    c = np.array([s["c"] for s in stages], dtype=float)
    g = np.zeros((n, n))
    b = np.zeros(n)
    for k, s in enumerate(stages):
        gk = 1.0 / s["r"]
        g[k, k] += gk
        if k + 1 < n:
            g[k + 1, k + 1] += gk
            g[k, k + 1] -= gk
            g[k + 1, k] -= gk
        else:
            b[k] = gk
    g += 0.0
    return c, g, b


def network_step(theta0: np.ndarray, c, g, p_vec, dt: float) -> np.ndarray:
    """Rise vector θ = T − T_a after ``dt`` at constant injected power: the exact solution
    θ(t) = e^{At}·θ0 + A⁻¹(e^{At} − I)·u, A = −C⁻¹G, u = C⁻¹P (augmented-matrix expm)."""
    n = len(c)
    a = -g / c[:, None]
    u = np.asarray(p_vec, dtype=float) / c
    m = np.zeros((n + 1, n + 1))
    m[:n, :n] = a * dt
    m[:n, n] = u * dt
    e = linalg.expm(m)
    return e[:n, :n] @ theta0 + e[:n, n]


def heat_to_ambient(theta0, c, g, b, p_vec, dt: float) -> float:
    """∫ b·θ(t) dt in J over one interval of constant power (adaptive quadrature of the
    closed form, rtol 1e-13)."""
    def q(t):
        return float(b @ network_step(theta0, c, g, p_vec, t)) if t > 0 else float(b @ theta0)
    return integrate.quad(q, 0.0, dt, epsabs=1e-12, epsrel=1e-13, limit=200)[0]


def reversals(series: list[float]) -> list[float]:
    """Peaks and valleys (first and last point kept, plateaus and monotone points dropped)."""
    pts: list[float] = []
    for x in series:
        if pts and x == pts[-1]:
            continue
        if len(pts) >= 2 and (pts[-1] - pts[-2]) * (x - pts[-1]) > 0:
            pts[-1] = x
            continue
        pts.append(x)
    return pts


def rainflow_astm(series: list[float]) -> list[dict]:
    """ASTM E1049-85 §5.4.4 (rainflow, history not repetitive), in counting order.

    Step 1 read the next peak or valley (end of data: step 6); step 2 fewer than 3 points:
    step 1, else X = the most recent range, Y = the previous one; step 3 X < Y: step 1;
    step 4 Y contains the starting point S: step 5, else count Y as one cycle, discard its
    two points, step 2; step 5 count Y as a half cycle, discard its first point, S moves to
    its second point, step 2; step 6 count every remaining range as a half cycle.
    """
    out = []
    pts: list[float] = []
    s_idx = 0  # index of the starting point S in ``pts`` (always the first point kept)
    for x in reversals(series):
        pts.append(x)
        while len(pts) >= 3:
            x_rng = abs(pts[-1] - pts[-2])
            y_a, y_b = pts[-3], pts[-2]
            if x_rng < abs(y_b - y_a):
                break
            if len(pts) - 3 == s_idx:  # Y = (S, next): contains the starting point
                out.append({"range": abs(y_b - y_a), "mean": 0.5 * (y_a + y_b), "count": 0.5})
                del pts[-3]
            else:
                out.append({"range": abs(y_b - y_a), "mean": 0.5 * (y_a + y_b), "count": 1.0})
                del pts[-3:-1]
    for a, b in zip(pts, pts[1:]):
        out.append({"range": abs(b - a), "mean": 0.5 * (a + b), "count": 0.5})
    return out
