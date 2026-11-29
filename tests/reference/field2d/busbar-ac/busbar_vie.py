"""Volume integral equation (VIE, PEEC-like) solver for the AC impedance per unit length of a
rectangular bar w × t with a coaxial return circle of radius R (A_z = 0 on the circle).

Independent of any FEM: unknown is the current density J_z in the bar, piecewise constant on a
graded tensor grid, collocated at the cell centres. With the Dirichlet Green's function of the
disc |r| < R,

    G(r, r') = −(1/2π)·[ln|r − r'| − ln(|r'|·|r − r'*|/R)],   r'* = R²·r'/|r'|²,

A_z = μ0·∫ G·J dA' and inside the conductor J/σ + jω·A_z = E (uniform field per unit length),
∫ J dA = I. Then Z' = E/I = R' + jωL'. The singular part ln|r − r'| is integrated exactly over
each rectangular cell (closed-form antiderivative); the image part is smooth (r'* lies outside
the circle, R ≥ 2·half-diagonal) and uses a 3×3 Gauss rule per cell. Quarter symmetry
J(±x, ±y) = J(x, y) of the coaxial geometry reduces the unknowns by 4.

NumPy only, no Jouleon.
"""

from __future__ import annotations

import math

import numpy as np

MU0 = 1.25663706212e-6  # H/m, CODATA 2018 (as all field2d cases)


def _f_ln(u, v):
    """F(u, v) = ∫∫ ln√(u² + v²) du dv, with F(0, ·) = F(·, 0) = 0 consistent limits."""
    r2 = u * u + v * v
    with np.errstate(divide="ignore", invalid="ignore"):
        lnr = np.where(r2 > 0, 0.5 * np.log(np.where(r2 > 0, r2, 1.0)), 0.0)
        a1 = np.where(u != 0, np.arctan(v / np.where(u != 0, u, 1.0)), 0.0)
        a2 = np.where(v != 0, np.arctan(u / np.where(v != 0, v, 1.0)), 0.0)
    return u * v * (lnr - 1.5) + 0.5 * u * u * a1 + 0.5 * v * v * a2


def rect_log_integral(x, y, x1, x2, y1, y2):
    """∫_{x1}^{x2}∫_{y1}^{y2} ln|(x, y) − (x', y')| dy' dx' (exact)."""
    u1, u2 = x - x2, x - x1
    v1, v2 = y - y2, y - y1
    return _f_ln(u2, v2) - _f_ln(u1, v2) - _f_ln(u2, v1) + _f_ln(u1, v1)


def graded_edges(a: float, n: int, beta: float) -> np.ndarray:
    """n cells on [0, a], fine at x = a (the surface), smooth map x = a·(1 − sinh(β(1−s))/sinh β)."""
    s = np.linspace(0.0, 1.0, n + 1)
    return a * (1.0 - np.sinh(beta * (1.0 - s)) / math.sinh(beta))


def kernel(w: float, t: float, r_ret: float, nx: int, ny: int, beta_x: float, beta_y: float):
    """(K, area): K[i, j] = ∫ G(r_i, r') dA' over source cell j and its 3 mirror images (m²·…,
    dimensionless Green's function), area[j] of the quarter cells in m². Frequency independent."""
    xe = graded_edges(w / 2, nx, beta_x)
    ye = graded_edges(t / 2, ny, beta_y)
    xc, yc = 0.5 * (xe[1:] + xe[:-1]), 0.5 * (ye[1:] + ye[:-1])
    dx, dy = np.diff(xe), np.diff(ye)
    X, Y = np.meshgrid(xc, yc, indexing="ij")
    DX, DY = np.meshgrid(dx, dy, indexing="ij")
    X1, Y1 = np.meshgrid(xe[:-1], ye[:-1], indexing="ij")
    xt, yt = X.ravel(), Y.ravel()
    area = (DX * DY).ravel()
    sx1, sx2 = X1.ravel(), (X1 + DX).ravel()
    sy1, sy2 = Y1.ravel(), (Y1 + DY).ravel()
    n = xt.size
    # Gauss 3×3 points of every source cell for the smooth image part
    g, gw = np.polynomial.legendre.leggauss(3)
    gx = 0.5 * (sx1[:, None] + sx2[:, None]) + 0.5 * (sx2 - sx1)[:, None] * g[None, :]
    gy = 0.5 * (sy1[:, None] + sy2[:, None]) + 0.5 * (sy2 - sy1)[:, None] * g[None, :]
    px = np.repeat(gx, 3, axis=1)  # (n, 9)
    py = np.tile(gy, (1, 3))
    pw = (np.outer(gw, gw).ravel()[None, :] * 0.25 * area[:, None])
    k = np.zeros((n, n))  # ∫ G dA' over the 4 mirror images of source j, at target i
    for sxs in (1.0, -1.0):
        for sys_ in (1.0, -1.0):
            a1, a2 = np.minimum(sxs * sx1, sxs * sx2), np.maximum(sxs * sx1, sxs * sx2)
            b1, b2 = np.minimum(sys_ * sy1, sys_ * sy2), np.maximum(sys_ * sy1, sys_ * sy2)
            k -= rect_log_integral(xt[:, None], yt[:, None], a1[None, :], a2[None, :],
                                   b1[None, :], b2[None, :]) / (2 * math.pi)
            qx, qy = sxs * px, sys_ * py  # (n, 9) source points
            q2 = qx * qx + qy * qy
            ix, iy = r_ret**2 * qx / q2, r_ret**2 * qy / q2
            lq = np.log(np.sqrt(q2) / r_ret)
            for c in range(0, n, 256):  # chunks of targets keep the (n, n, 9) array small
                d = np.hypot(xt[c:c + 256, None, None] - ix[None], yt[c:c + 256, None, None] - iy[None])
                k[c:c + 256] += ((np.log(d) + lq[None]) * pw[None]).sum(axis=2) / (2 * math.pi)
    return k, area


def impedances(k: np.ndarray, area: np.ndarray, sigma: float, freqs) -> list[complex]:
    """Z'(f) in Ω/m for each f in Hz (f > 0) from the kernel of `kernel` (I = 1 A)."""
    return [_solve(k, area, sigma, f) for f in freqs]


def dc_inductance(k: np.ndarray, area: np.ndarray) -> float:
    """L' in H/m of a uniform current density: L' = μ0·∫∫ G·J·J dA dA'/I² (collocation)."""
    a_tot = 4.0 * area.sum()
    j = np.full(area.size, 1.0 / a_tot)
    return float(MU0 * 4.0 * np.sum(area * j * (k @ j)))


def _solve(k: np.ndarray, area: np.ndarray, sigma: float, f: float) -> complex:
    n = area.size
    omega = 2 * math.pi * f
    m = np.zeros((n + 1, n + 1), dtype=complex)
    m[:n, :n] = 1j * omega * MU0 * k + np.eye(n) / sigma
    m[:n, n] = -1.0  # − E
    m[n, :n] = 4.0 * area  # total current of the 4 quarters
    rhs = np.zeros(n + 1, dtype=complex)
    rhs[n] = 1.0  # I = 1 A
    sol = np.linalg.solve(m, rhs)
    return complex(sol[n])
