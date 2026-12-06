"""Independent reference solutions (closed forms and exact linear-ODE solutions).

Nothing here calls a simulator: the expected values come from the circuit equations written
out by hand, so they can judge every tool, Jouleon included.
"""

from __future__ import annotations

import numpy as np


def rc_step(t, v, r, c):
    tau = r * c
    return {"v_c": v * (1.0 - np.exp(-t / tau)), "i_r": v / r * np.exp(-t / tau)}


def rlc_ringdown(t, v0, r, l, c):
    alpha = r / (2.0 * l)
    wd = np.sqrt(1.0 / (l * c) - alpha**2)
    env = np.exp(-alpha * t)
    v_c = v0 * env * (np.cos(wd * t) + alpha / wd * np.sin(wd * t))
    # Loop current from C+ through R and L to ground: i = -C dv_c/dt = V0/(L wd) e^(-at) sin(wd t).
    i_l = v0 / (l * wd) * env * np.sin(wd * t)
    return {"v_c": v_c, "i_l": i_l}


def cauer_ladder(t, p, t_amb, r, c):
    """Node temperatures of a Cauer ladder: C dT/dt = -G (T - T_amb) + P e_1, T(0) = T_amb.

    The rise theta = T - T_amb solves theta' = A theta + b with A = -C^-1 G, b = C^-1 P e_1, so
    theta(t) = theta_inf + exp(A t)(theta(0) - theta_inf), theta_inf = G^-1 P e_1, evaluated by
    eigen-decomposition (A is similar to a symmetric matrix, so its eigenvalues are real).
    """
    n = len(r)
    g = np.zeros((n, n))
    for k in range(n):
        gk = 1.0 / r[k]
        g[k, k] += gk
        if k + 1 < n:
            g[k + 1, k + 1] += gk
            g[k, k + 1] -= gk
            g[k + 1, k] -= gk
    # The last resistor ties node n-1 to ambient, which is already in g[n-1, n-1] above.
    cvec = np.asarray(c, dtype=float)
    a = -g / cvec[:, None]
    q = np.zeros(n)
    q[0] = p
    theta_inf = np.linalg.solve(g, q)
    lam, vecs = np.linalg.eig(a)
    coef = np.linalg.solve(vecs, -theta_inf)
    theta = theta_inf[:, None] + np.real(vecs @ (coef[:, None] * np.exp(np.outer(lam, t))))
    return {"t_j": t_amb + theta[0], "t_case": t_amb + theta[n - 1]}


MODELS = {"rc_step": rc_step, "rlc_ringdown": rlc_ringdown, "cauer_ladder": cauer_ladder}


def analytic(case) -> dict | None:
    ref = case.reference
    if ref.get("kind") != "analytic":
        return None
    return MODELS[ref["model"]](case.grid, **ref["params"])
