"""Shared helpers for the ``field2d/*`` oracles (phase 5, 2D field cases).

Independent of Jouleon: NumPy/SciPy and the standard library only. SI units in every variable
(m, S/m, H/m, F/m, Hz, A, Ω). Phasors are peak values; time-averaged loss is ½·R·|I|².

Contents
- physical constants (CODATA 2018, stated in every case README),
- closed forms used by several cases (coax, Bessel round wire, slot conductor, microstrip),
- independent numerical routes used by the oracles:
  * a small P1 finite-element code on structured meshes (manufactured solution, convergence),
  * a radial ODE solver for the round wire, a 1D diffusion solver for the slot conductor,
  * a Galerkin method of moments in the spectral domain for the microstrip,
  * the multipole/Bessel series solution of two parallel round wires (proximity effect),
  * the Maxwell/Neumann mutual inductance of coaxial circular filaments.
"""

from __future__ import annotations

import math

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy import integrate, special

# Physical constants. CODATA 2018 values, as required by physics-validation.md.
MU0 = 1.25663706212e-6  # H/m (CODATA 2018, not 4π·1e-7)
EPS0 = 8.8541878128e-12  # F/m (CODATA 2018)
C0 = 299792458.0  # m/s, exact
SIGMA_CU = 5.8e7  # S/m, copper at 20 °C (physics-validation.md default)


def skin_depth(f: float, sigma: float, mu: float = MU0) -> float:
    """δ = √(2/(ω·μ·σ)) in m."""
    return math.sqrt(2.0 / (2.0 * math.pi * f * mu * sigma))


# ---------------------------------------------------------------------------------------------
# Closed forms
# ---------------------------------------------------------------------------------------------


def coax_c(a: float, b: float, eps_r: float) -> float:
    """C' = 2π·ε/ln(b/a) in F/m."""
    return 2.0 * math.pi * EPS0 * eps_r / math.log(b / a)


def tube_l_internal(r_in: float, r_out: float, outer_is_return: bool) -> float:
    """Internal inductance per length (H/m) of a tube r_in..r_out with uniform DC current.

    Energy in the tube wall from H(r) = I·(r² − r_in²)/((r_out² − r_in²)·2πr) for a forward
    conductor (current enclosed grows outwards), or H(r) = I·(r_out² − r²)/(...) for the outer
    return conductor of a coax (enclosed current falls to zero at r_out).
    """
    a2, b2 = r_in**2, r_out**2
    d = b2 - a2
    if outer_is_return:
        # μ0/(2π)·[c⁴·ln(c/b)/(c²−b²)² − (3c²−b²)/(4(c²−b²))] with b = r_in, c = r_out
        return MU0 / (2 * math.pi) * (b2**2 * math.log(r_out / r_in) / d**2 - (3 * b2 - a2) / (4 * d))
    # forward tube: μ0/(2π)·[a⁴·ln(b/a)/(b²−a²)² − (3a²−b²)/(4(b²−a²))] with a = r_in, b = r_out
    return MU0 / (2 * math.pi) * (a2**2 * math.log(r_out / r_in) / d**2 - (3 * a2 - b2) / (4 * d))


def round_wire_z(a: float, sigma: float, f: float, mu: float = MU0) -> complex:
    """Internal impedance per length (Ω/m) of a round wire: Z' = k·J0(ka)/(2π·a·σ·J1(ka)),
    k = (1 − j)/δ (e^{jωt} convention). DC limit 1/(σπa²) + jω·μ/(8π)."""
    k = (1 - 1j) / skin_depth(f, sigma, mu)
    return k * special.jv(0, k * a) / (2 * math.pi * a * sigma * special.jv(1, k * a))


def slot_z(h: float, b: float, sigma: float, f: float) -> complex:
    """Internal impedance per length (Ω/m) of a conductor h × b filling an ideal (μ → ∞) slot:
    Z' = κ·coth(κh)/(σ·b), κ = (1 + j)/δ. DC limit 1/(σbh) + jω·μ0·h/(3b)."""
    kap = (1 + 1j) / skin_depth(f, sigma)
    return kap / (sigma * b) / np.tanh(kap * h)


def slot_ratios(xi: float) -> tuple[float, float]:
    """Field's factors for a conductor in a slot, ξ = h/δ:
    R_ac/R_dc = ξ·(sinh 2ξ + sin 2ξ)/(cosh 2ξ − cos 2ξ),
    X_ac/X_dc = 3/(2ξ)·(sinh 2ξ − sin 2ξ)/(cosh 2ξ − cos 2ξ)."""
    s, c = math.sinh(2 * xi), math.cosh(2 * xi)
    den = c - math.cos(2 * xi)
    return xi * (s + math.sin(2 * xi)) / den, 1.5 / xi * (s - math.sin(2 * xi)) / den


def hammerstad_jensen(w: float, h: float, eps_r: float) -> dict:
    """Microstrip with zero strip thickness, Hammerstad & Jensen, "Accurate models for microstrip
    computer-aided design", IEEE MTT-S Digest 1980, pp. 407–409, eqs. (2)–(4).

    Returns z0 (Ω), eps_eff, c_per_m (F/m, with dielectric) and c0_per_m (F/m, air).
    """
    u = w / h
    eta0 = MU0 * C0  # free-space wave impedance in Ω (from the same constants)
    f_u = 6.0 + (2 * math.pi - 6.0) * math.exp(-((30.666 / u) ** 0.7528))
    z01 = eta0 / (2 * math.pi) * math.log(f_u / u + math.sqrt(1.0 + (2.0 / u) ** 2))
    a = 1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((eps_r - 0.9) / (eps_r + 3)) ** 0.053
    eps_eff = (eps_r + 1) / 2 + (eps_r - 1) / 2 * (1 + 10 / u) ** (-a * b)
    z0 = z01 / math.sqrt(eps_eff)
    c0 = 1.0 / (C0 * z01)  # air line: Z01 = 1/(c0·C0')
    return {"z0_ohm": z0, "eps_eff": eps_eff, "c_per_m": eps_eff * c0, "c0_per_m": c0}


def filament_m_elliptic(r1: float, r2: float, dz: float) -> float:
    """Mutual inductance (H) of two coaxial circular filaments (Maxwell):
    M = μ0·√(r1·r2)·[(2/k − k)·K(k) − (2/k)·E(k)], k² = 4·r1·r2/((r1 + r2)² + dz²)."""
    m = 4 * r1 * r2 / ((r1 + r2) ** 2 + dz**2)  # parameter m = k² (SciPy convention)
    k = math.sqrt(m)
    return MU0 * math.sqrt(r1 * r2) * ((2 / k - k) * special.ellipk(m) - 2 / k * special.ellipe(m))


def filament_m_neumann(r1: float, r2: float, dz: float) -> float:
    """Same quantity from the Neumann double-loop integral, reduced to one angle:
    M = μ0·r1·r2/2 · ∫₀^{2π} cos φ / √(r1² + r2² − 2·r1·r2·cos φ + dz²) dφ."""

    def g(phi):
        return math.cos(phi) / math.sqrt(r1 * r1 + r2 * r2 - 2 * r1 * r2 * math.cos(phi) + dz * dz)

    val, _ = integrate.quad(g, 0.0, 2 * math.pi, epsabs=0, epsrel=1e-13, limit=200)
    return MU0 * r1 * r2 / 2 * val


def coil_m(c1: dict, c2: dict, filament, n_gauss: int) -> float:
    """Mutual inductance (H) of two coaxial coils with rectangular cross-sections and uniform
    current density: N1·N2 times the filament M averaged over both cross-sections
    (Gauss–Legendre product rule; the sections do not overlap, so the integrand is smooth)."""
    x, wq = np.polynomial.legendre.leggauss(n_gauss)

    def nodes(c):
        r = 0.5 * (c["r_min"] + c["r_max"]) + 0.5 * (c["r_max"] - c["r_min"]) * x
        z = 0.5 * (c["z_min"] + c["z_max"]) + 0.5 * (c["z_max"] - c["z_min"]) * x
        return r, z

    r1, z1 = nodes(c1)
    r2, z2 = nodes(c2)
    total = 0.0
    for i in range(n_gauss):
        for j in range(n_gauss):
            for k in range(n_gauss):
                for m in range(n_gauss):
                    total += wq[i] * wq[j] * wq[k] * wq[m] * filament(r1[i], r2[k], z2[m] - z1[j])
    return c1["turns"] * c2["turns"] * total / 16.0  # Σw = 2 per dimension → divide by 2⁴


# ---------------------------------------------------------------------------------------------
# Independent numerical routes
# ---------------------------------------------------------------------------------------------


def round_wire_z_ode(a: float, sigma: float, f: float, mu: float = MU0) -> complex:
    """Round-wire internal impedance from a numerical solution of the radial diffusion equation
    J'' + J'/r − jωμσ·J = 0 (no Bessel functions): integrate from the axis with the regular
    start J = 1, J' = 0 (series start at r0), then Z' = (J(a)/σ)/I with I = 2π∫J·r dr."""
    q = 1j * 2 * math.pi * f * mu * sigma
    r0 = a * 1e-6
    # regular series J = 1 + q·r²/4 + q²·r⁴/64 at r0
    y0 = [1 + q * r0**2 / 4 + q**2 * r0**4 / 64, q * r0 / 2 + q**2 * r0**3 / 16, 0.0]

    def rhs(r, y):
        j, dj, _ = y
        return [dj, q * j - dj / r, 2 * math.pi * r * j]

    # complex ODE solved as such; I(r) = ∫ 2πrJ dr is the third state
    sol = integrate.solve_ivp(rhs, (r0, a), np.array(y0, dtype=complex), method="DOP853", rtol=1e-12, atol=1e-14)
    j_a, _, i_tot = sol.y[:, -1]
    i_tot += math.pi * r0**2 * y0[0]  # the tiny disc r < r0
    return complex(j_a / sigma / i_tot)


def slot_z_ode(h: float, b: float, sigma: float, f: float) -> complex:
    """Slot-conductor impedance from a 1D numerical solve of H'' = jωμ0σ·H on 0 ≤ y ≤ h with
    H(0) = 0 (ideal iron at the slot bottom) and H(h) = I/b (Ampère at the slot opening, I = 1 A).
    Then J = dH/dy, E = J/σ and Z' = E(h)/I (no hyperbolic functions used)."""
    q = 1j * 2 * math.pi * f * MU0 * sigma
    # linear problem: shoot from the bottom with H = 0, H' = 1 and scale to H(h) = I/b
    sol = integrate.solve_ivp(
        lambda y, s: [s[1], q * s[0]], (0.0, h), np.array([0.0, 1.0], dtype=complex),
        method="DOP853", rtol=1e-12, atol=1e-30,
    )
    h_top, dh_top = sol.y[:, -1]
    j_top = dh_top * (1.0 / b) / h_top
    return complex(j_top / sigma)


def microstrip_c_mom(w: float, h: float, eps_r: float, n_basis: int = 6) -> float:
    """C' (F/m) of a zero-thickness strip of width w on a grounded slab (height h, ε_r), air above,
    by Galerkin's method in the spectral domain (Yamashita & Mittra 1968; Itoh & Mittra 1973).

    Spectral Green's function at the interface for a line charge:
    G(β) = 1/(ε0·|β|·(1 + ε_r·coth(|β|h))).
    Basis (even, with Maxwell's edge singularity): T_2m(2x/w)/√(1 − (2x/w)²), whose Fourier
    transform is π·(w/2)·(−1)^m·J_2m(β·w/2). Galerkin with φ = 1 V on the strip.
    """
    half = w / 2

    def ft(m, beta):
        return math.pi * half * (-1) ** m * special.jv(2 * m, beta * half)

    def green(beta):
        # β·coth(βh) → 1/h for βh → 0 (series x/tanh x = 1 + x²/3), → β for large βh
        x = beta * h
        b_coth = (1 + x * x / 3) / h if x < 1e-4 else (beta if x > 40 else beta / math.tanh(x))
        return 1.0 / (EPS0 * (beta + eps_r * b_coth))

    # tail: for β > B the Green function is 1/(ε0·β·(1 + ε_r)) and J_2m(x)·J_2n(x) averages to
    # (−1)^(m−n)/(π·x), which cancels the sign (−1)^(m+n) of the transforms:
    # ∫_B^∞ ≈ (π·half)²/(π·half·ε0·(1 + ε_r)·B)
    b_max = 4000.0 / half
    k = np.zeros((n_basis, n_basis))
    for m in range(n_basis):
        for n in range(m, n_basis):

            def integrand(beta, m=m, n=n):
                return ft(m, beta) * ft(n, beta) * green(beta)

            # split at the Bessel zeros scale to help quad with the oscillation
            edges = np.concatenate([[0.0], np.geomspace(0.01 / half, b_max, 400)])
            val = 0.0
            for lo, hi in zip(edges[:-1], edges[1:]):
                v, _ = integrate.quad(integrand, lo, hi, epsabs=0, epsrel=1e-10, limit=200)
                val += v
            # asymptotic tail (the oscillating part of J_2m·J_2n is neglected)
            val += (math.pi * half) ** 2 / (math.pi * half * EPS0 * (1 + eps_r) * b_max)
            k[m, n] = k[n, m] = val / math.pi  # (1/2π)∫_{-∞}^{∞} = (1/π)∫_0^∞
    rhs = np.zeros(n_basis)
    rhs[0] = math.pi * half  # ∫ f_0(x)·1 dx; ∫ f_m dx = 0 for m ≥ 1
    c = np.linalg.solve(k, rhs)
    return float(c[0] * math.pi * half)  # Q' = Σ c_n ∫ f_n dx


def two_wire_series(a: float, d: float, sigma: float, f: float, n_terms: int = 40) -> dict:
    """Exact 2D eddy-current solution of two parallel round wires (radius a, centre distance d,
    currents +I and −I, I = 1 A peak, μ = μ0 everywhere) as a multipole/Bessel series.

    Wire 1 local polar coordinates (r, θ), θ = 0 towards wire 2. By the odd mirror symmetry the
    field of wire 2 is −(field of wire 1) mirrored, so only wire 1's coefficients are unknown:
      outside: A = a0·ln r + Σ a_n r^−n cos nθ   (own sources)  + Σ b_m r^m cos mθ (wire 2),
      inside:  A = C + Σ c_n J_n(k r) cos nθ,   k² = −jωμ0σ,
    with a0 = −μ0·I/(2π) (Ampère) and, from ln(d − w) and (d − w)^−n expanded in w = r e^{iθ},
      b_m = a0/(m·d^m) − Σ_n a_n·C(n+m−1, m)·d^−(n+m)   (m ≥ 1).
    Continuity of A and ∂A/∂r at r = a gives a_n = b_n·a^{2n}·(n − g_n)/(n + g_n),
    g_n = k·a·J_n'(ka)/J_n(ka), a linear system for a_n. Then c_n follow, the current density is
    J = −jωσ·Σ c_n J_n(kr) cos nθ, and the loss per wire is P' = ∫|J|²/(2σ) dA.

    Returns r_per_m (Ω/m, loop resistance of both wires) and r_dc_per_m.
    """
    omega = 2 * math.pi * f
    k = (1 - 1j) / skin_depth(f, sigma)
    i_peak = 1.0
    a0 = -MU0 * i_peak / (2 * math.pi)
    n = np.arange(1, n_terms + 1)
    ka = k * a
    jn = special.jv(n, ka)
    jnp = special.jvp(n, ka)
    g = ka * jnp / jn
    # Surface-normalised unknowns α_n = a_n·a^−n and β_m = b_m·a^m (only powers of a/d < 1):
    #   α_n = t_n·β_n,  t_n = (n − g_n)/(n + g_n)
    #   β_m = a0·(a/d)^m/m − Σ_n α_n·C(n+m−1, m)·(a/d)^(n+m)
    t = (n - g) / (n + g)
    rho = a / d
    s_vec = a0 * rho**n / n
    p = np.array([[-math.comb(int(nn + m - 1), int(m)) * rho ** int(nn + m) for nn in n] for m in n])
    beta = np.linalg.solve(np.eye(n_terms) - p * t[None, :], s_vec)
    alpha = t * beta
    # c_n·J_n(ka) = α_n + β_n (continuity of A at r = a); c_0·J_0 from the n = 0 flux condition
    cs = alpha + beta  # = c_n·J_n(ka)
    c0 = -a0 / (a * k * special.jv(1, ka))

    def radial(order, norm):
        # ∫_0^a |J_n(kr)/norm|²·r dr (normalised to the surface value, no overflow)
        v, _ = integrate.quad(
            lambda r: abs(special.jv(order, k * r) / norm) ** 2 * r, 0, a, epsabs=0, epsrel=1e-12, limit=400
        )
        return v

    integral = 2 * math.pi * abs(c0) ** 2 * radial(0, 1.0)
    for i, nn in enumerate(n):
        if abs(cs[i]) < 1e-14 * abs(a0):
            continue
        integral += math.pi * abs(cs[i]) ** 2 * radial(int(nn), jn[i])
    p_wire = (omega * sigma) ** 2 * integral / (2 * sigma)
    r_wire = 2 * p_wire / i_peak**2
    return {"r_per_m": 2 * r_wire, "r_dc_per_m": 2 / (sigma * math.pi * a * a)}


def two_wire_skin_limit_factor(a: float, d: float) -> float:
    """High-frequency (δ ≪ a) proximity factor of a two-wire line relative to two isolated
    wires: (d/2a)/√((d/2a)² − 1) (surface current from the image line charges at ±√(h² − a²))."""
    x = d / (2 * a)
    return x / math.sqrt(x * x - 1)


# ---------------------------------------------------------------------------------------------
# Minimal P1 finite elements (structured meshes), for convergence self-checks only
# ---------------------------------------------------------------------------------------------


def mesh_unit_square(n: int):
    """Structured n×n square, each cell split into two triangles (alternating diagonal)."""
    x = np.linspace(0, 1, n + 1)
    xx, yy = np.meshgrid(x, x, indexing="ij")
    nodes = np.column_stack([xx.ravel(), yy.ravel()])
    idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    tris = []
    for i in range(n):
        for j in range(n):
            p0, p1, p2, p3 = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
            if (i + j) % 2 == 0:
                tris += [(p0, p1, p2), (p0, p2, p3)]
            else:
                tris += [(p0, p1, p3), (p1, p2, p3)]
    boundary = np.where((nodes[:, 0] == 0) | (nodes[:, 0] == 1) | (nodes[:, 1] == 0) | (nodes[:, 1] == 1))[0]
    return nodes, np.array(tris), boundary


def mesh_polar(radii: np.ndarray, n_theta: int):
    """Structured polar mesh: rings at ``radii`` (radii[0] may be 0: centre fan), n_theta sectors.
    Ring nodes lie on the true circles, so refining by doubling radii and n_theta re-samples
    the curved boundaries. Returns nodes, triangles, ring index per node."""
    th = np.linspace(0, 2 * math.pi, n_theta, endpoint=False)
    nodes, ring, rows = [], [], []
    for k, r in enumerate(radii):
        if r == 0.0:
            rows.append([len(nodes)])
            nodes.append((0.0, 0.0))
            ring.append(k)
            continue
        row = []
        for t in th:
            row.append(len(nodes))
            nodes.append((r * math.cos(t), r * math.sin(t)))
            ring.append(k)
        rows.append(row)
    tris = []
    for k in range(len(radii) - 1):
        inner, outer = rows[k], rows[k + 1]
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            if len(inner) == 1:
                tris.append((inner[0], outer[j], outer[jn]))
            else:
                tris += [(inner[j], outer[j], outer[jn]), (inner[j], outer[jn], inner[jn])]
    return np.array(nodes), np.array(tris), np.array(ring)


def p1_geometry(nodes, tris):
    """Areas and constant shape-function gradients of every triangle."""
    p = nodes[tris]  # (T, 3, 2)
    d1 = p[:, 1] - p[:, 0]
    d2 = p[:, 2] - p[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    area = 0.5 * np.abs(det)
    # gradients of barycentric coordinates
    inv = np.empty((len(tris), 2, 2))
    inv[:, 0, 0] = d2[:, 1] / det
    inv[:, 0, 1] = -d2[:, 0] / det
    inv[:, 1, 0] = -d1[:, 1] / det
    inv[:, 1, 1] = d1[:, 0] / det
    g1, g2 = inv[:, 0], inv[:, 1]
    grads = np.stack([-g1 - g2, g1, g2], axis=1)  # (T, 3, 2)
    return area, grads


def p1_assemble(nodes, tris, coef_k, coef_m=None, coef_f=None):
    """Assembles K = Σ coef_k·∫∇Ni·∇Nj, M = Σ coef_m·∫Ni·Nj (consistent mass) and
    F = Σ coef_f·∫Ni (per-triangle constant coefficients; may be complex)."""
    area, grads = p1_geometry(nodes, tris)
    n = len(nodes)
    ke = np.einsum("t,tid,tjd->tij", area, grads, grads) * np.asarray(coef_k)[:, None, None]
    rows = np.repeat(tris, 3, axis=1).ravel()
    cols = np.tile(tris, (1, 3)).ravel()
    k = sp.coo_matrix((ke.ravel(), (rows, cols)), shape=(n, n)).tocsr()
    m = f = None
    if coef_m is not None:
        me = np.array([[2, 1, 1], [1, 2, 1], [1, 1, 2]]) / 12.0
        mv = (area * np.asarray(coef_m))[:, None, None] * me[None]
        m = sp.coo_matrix((mv.ravel(), (rows, cols)), shape=(n, n)).tocsr()
    if coef_f is not None:
        fv = np.repeat((area * np.asarray(coef_f) / 3.0)[:, None], 3, axis=1)
        f = np.zeros(n, dtype=np.result_type(fv, float))
        np.add.at(f, tris.ravel(), fv.ravel())
    return k, m, f, area, grads


def solve_dirichlet(a, rhs, fixed: np.ndarray, values: np.ndarray):
    """Solves a·u = rhs with u[fixed] = values (direct sparse LU)."""
    n = a.shape[0]
    u = np.zeros(n, dtype=np.result_type(a.dtype, rhs.dtype, values.dtype))
    u[fixed] = values
    free = np.setdiff1d(np.arange(n), fixed)
    r = rhs - a @ u
    u[free] = spla.spsolve(a[free][:, free].tocsc(), r[free])
    return u


def observed_order(q: list[float]) -> tuple[float, float]:
    """Observed order p and Richardson-extrapolated value from three values at h, h/2, h/4."""
    p = math.log2(abs((q[-3] - q[-2]) / (q[-2] - q[-1])))
    return p, q[-1] + (q[-1] - q[-2]) / (2**p - 1)


# Degree-4 Gauss rule on triangles (Dunavant, 6 points): barycentric (λ1, λ2) and weights.
_TRI_Q = (
    ((0.445948490915965, 0.445948490915965), 0.223381589678011),
    ((0.108103018168070, 0.445948490915965), 0.223381589678011),
    ((0.445948490915965, 0.108103018168070), 0.223381589678011),
    ((0.091576213509771, 0.091576213509771), 0.109951743655322),
    ((0.816847572980459, 0.091576213509771), 0.109951743655322),
    ((0.091576213509771, 0.816847572980459), 0.109951743655322),
)


def laplace_manufactured_errors(n: int) -> tuple[float, float]:
    """Own P1 solve of Δu = 0 on the unit square (n×n cells) with u = sin(πx)·sinh(πy)/sinh(π)
    on the boundary. Returns the L2 error and the H1-seminorm error (degree-4 quadrature)."""
    nodes, tris, bd = mesh_unit_square(n)
    s = math.sinh(math.pi)

    def ex(x, y):
        return np.sin(np.pi * x) * np.sinh(np.pi * y) / s

    k, _, _, area, grads = p1_assemble(nodes, tris, np.ones(len(tris)))
    u = solve_dirichlet(k, np.zeros(len(nodes)), bd, ex(nodes[bd, 0], nodes[bd, 1]))
    p = nodes[tris]
    gh = np.einsum("ti,tid->td", u[tris], grads)
    e2 = h1 = 0.0
    for (l1, l2), wq in _TRI_Q:
        l0 = 1 - l1 - l2
        xy = l0 * p[:, 0] + l1 * p[:, 1] + l2 * p[:, 2]
        uh = l0 * u[tris[:, 0]] + l1 * u[tris[:, 1]] + l2 * u[tris[:, 2]]
        e2 += np.sum(wq * area * (uh - ex(xy[:, 0], xy[:, 1])) ** 2)
        gx = np.pi * np.cos(np.pi * xy[:, 0]) * np.sinh(np.pi * xy[:, 1]) / s
        gy = np.pi * np.sin(np.pi * xy[:, 0]) * np.cosh(np.pi * xy[:, 1]) / s
        h1 += np.sum(wq * area * ((gh[:, 0] - gx) ** 2 + (gh[:, 1] - gy) ** 2))
    return math.sqrt(e2), math.sqrt(h1)


def fem_coax_c(m: int, a: float, b: float, eps_r: float) -> float:
    """Own P1 F4 solve of a coax on a structured polar mesh (refinement level m): C' = ∫ε|∇φ|²
    for φ = 1 V on the inner and 0 V on the outer conductor."""
    radii = np.linspace(a, b, 4 * m + 1)
    nodes, tris, ring = mesh_polar(radii, 16 * m)
    k, _, _, _, _ = p1_assemble(nodes, tris, np.full(len(tris), EPS0 * eps_r))
    fixed = np.where((ring == 0) | (ring == len(radii) - 1))[0]
    u = solve_dirichlet(k, np.zeros(len(nodes)), fixed, (ring[fixed] == 0).astype(float))
    return float(u @ (k @ u))


def fem_coax_l(m: int, a: float, b: float, c: float) -> float:
    """Own P1 F2 solve of a coax with a thick outer conductor (b..c), 1 A uniform in each
    conductor, A = 0 at r = c (no field outside): L' = ∫A·J dA / I²."""
    radii = np.concatenate([np.linspace(0, a, 4 * m + 1), np.linspace(a, b, 6 * m + 1)[1:], np.linspace(b, c, 2 * m + 1)[1:]])
    nodes, tris, ring = mesh_polar(radii, 16 * m)
    rc = np.linalg.norm(nodes[tris].mean(axis=1), axis=1)
    j = np.where(rc < a, 1 / (math.pi * a * a), np.where(rc > b, -1 / (math.pi * (c * c - b * b)), 0.0))
    k, _, f, _, _ = p1_assemble(nodes, tris, np.full(len(tris), 1 / MU0), coef_f=j)
    fixed = np.where(ring == len(radii) - 1)[0]
    a_z = solve_dirichlet(k, f, fixed, np.zeros(len(fixed)))
    return float(a_z @ f)


def fem_round_wire_z(m: int, a: float, r_return: float, sigma: float, f: float) -> complex:
    """Own P1 F3 solve of a round wire with A = 0 at r_return, voltage driven: with E0 = 1 V/m,
    (K + jωσM)A = σ·E0·∫N over the conductor, I = σ·E0·Area − jωσ∫A; Z' = E0/I (Ω/m)."""
    radii = np.concatenate([np.linspace(0, a, 8 * m + 1), np.geomspace(a, r_return, 6 * m + 1)[1:]])
    nodes, tris, ring = mesh_polar(radii, 16 * m)
    cond = (np.linalg.norm(nodes[tris].mean(axis=1), axis=1) < a).astype(float)
    w = 2 * math.pi * f
    k, mm, fc, area, _ = p1_assemble(nodes, tris, np.full(len(tris), 1 / MU0), coef_m=1j * w * sigma * cond, coef_f=sigma * cond)
    fixed = np.where(ring == len(radii) - 1)[0]
    a_z = solve_dirichlet(k + mm, fc.astype(complex), fixed, np.zeros(len(fixed), complex))
    return complex(1.0 / (sigma * np.sum(area * cond) - 1j * w * (fc @ a_z)))


def convergence_check(values: list[float], exact: float, order_tol: float = 0.1, value_tol: float = 5e-4) -> tuple[float, float]:
    """Self-check of an own-FEM refinement study: observed order within order_tol of 2 and the
    extrapolated value within value_tol (relative) of the closed form. Returns (p, extrapolated)."""
    p, q_ext = observed_order(values)
    assert abs(p - 2.0) < order_tol, f"own FEM order {p:.3f}, expected 2"
    assert abs(q_ext / exact - 1) < value_tol, f"own FEM extrapolated {q_ext:.6g} vs closed form {exact:.6g}"
    return p, q_ext


def tube_z_ode(r_in: float, r_out: float, sigma: float, f: float) -> complex:
    """Internal impedance per length (Ω/m) of a tube r_in..r_out from the radial diffusion
    equation J'' + J'/r − jωμ0σ·J = 0 with J'(r_in) = 0 (no field in the hole), shot from r_in;
    Z' = (J(r_out)/σ)/I, I = 2π∫J·r dr."""
    q = 1j * 2 * math.pi * f * MU0 * sigma
    sol = integrate.solve_ivp(
        lambda r, y: [y[1], q * y[0] - y[1] / r, 2 * math.pi * r * y[0]],
        (r_in, r_out), np.array([1.0, 0.0, 0.0], dtype=complex), method="DOP853", rtol=1e-12, atol=1e-30,
    )
    j_out, _, i_tot = sol.y[:, -1]
    return complex(j_out / sigma / i_tot)


def energy_l_per_m(h_of_r, mu_of_r, breaks: list[float]) -> float:
    """L' = 2W'/I² (I = 1 A) with W' = ∫ μH²/2 · 2πr dr, by quadrature over the given radial
    pieces (each piece smooth). h_of_r: H(r) in A/m for I = 1 A."""
    total = 0.0
    for lo, hi in zip(breaks[:-1], breaks[1:]):
        v, _ = integrate.quad(lambda r: mu_of_r(r) * h_of_r(r) ** 2 * 2 * math.pi * r, lo, hi, epsabs=0, epsrel=1e-13)
        total += v
    return total
