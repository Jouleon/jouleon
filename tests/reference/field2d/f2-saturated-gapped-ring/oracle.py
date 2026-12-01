#!/usr/bin/env python3
"""Oracle for field2d/f2-saturated-gapped-ring: non-linear magnetostatics (F2) of a gapped ring
core (planar top view of a toroid, radial wedge gap) with an analytic B-H law, against a 1D
magnetic-circuit reference (issue #194 acceptance 2).

B-H law (initial permeability μ0·μ_ri, saturation polarisation J_s, dB/dH → μ0):
B(H) = μ0·H + (2·J_s/π)·atan(π·μ0·(μ_ri − 1)·H/(2·J_s)); the case gives it to the solver as a
table of 200 log-spaced points, the oracle uses the formula.

1D reference (radial filaments, no fringing): the core annulus r1 … r2 is split into
filaments; on the circle of radius r the path crosses core over (2π − θ_g)·r and the wedge gap
over θ_g·r, flux continuity keeps B(r) equal in both, and Ampère gives
N·I = H(B)·(2π − θ_g)·r + B·θ_g·r/μ0, solved for B(r) by brentq. The windings: +N turns
uniformly over r_i … r1, −N over r2 … r_o (planar, current along ±z), A_z = 0 on r = r_o.
In the winding annuli B_θ = μ0·H with H from Ampère around the enclosed current; with
B_θ = −∂A_z/∂r, A_z(r) = ∫_r^{r_o} B_θ dr' (quad), and the flux linkage per unit depth
λ' = (N/S1)·∫_{S1} A_z dA − (N/S2)·∫_{S2} A_z dA (S1, S2 the winding areas). λ = λ'·l_z.
L_app = λ/I, L_diff = dλ/dI by a central difference of the 1D model (step 1e-4·I).

Model difference to the 2D field (stated in the README): the wedge gap's fringing flux, about
0.7 % at the 10 µm gap (larger permeance than θ_g·r), and the circumferential redistribution
of B near the gap in saturation; budget 2 %. No Jouleon.

Usage: python3 tests/reference/field2d/f2-saturated-gapped-ring/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate, optimize

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

MU0 = 1.25663706212e-6


def b_of_h(h, mu_ri, j_s):
    return MU0 * h + 2 * j_s / math.pi * math.atan(math.pi * MU0 * (mu_ri - 1) * h / (2 * j_s))


def h_of_b(b, mu_ri, j_s):
    if b == 0:
        return 0.0
    hi = 1.0
    while b_of_h(hi, mu_ri, j_s) < b:
        hi *= 2
    return optimize.brentq(lambda h: b_of_h(h, mu_ri, j_s) - b, 0.0, hi, xtol=1e-14, rtol=1e-15)


def linkage(p: dict, i: float) -> float:
    ri, r1, r2, ro, th, n = p["r_i"], p["r1"], p["r2"], p["r_o"], p["theta_g"], p["turns"]
    mu_ri, j_s, l_z = p["mu_ri"], p["j_s"], p["l_z"]
    ni = n * i

    def b_core(r):
        f = lambda b: h_of_b(b, mu_ri, j_s) * (2 * math.pi - th) * r + b * th * r / MU0 - ni
        b_hi = MU0 * ni / (th * r) * 1.000001 + 1e-12  # all MMF in the gap bounds B from above
        return optimize.brentq(f, 0.0, b_hi, xtol=1e-15, rtol=1e-14)

    def b_theta(r):
        if r < ri or r > ro:
            return 0.0
        if r < r1:
            return MU0 * ni * (r * r - ri * ri) / (r1 * r1 - ri * ri) / (2 * math.pi * r)
        if r <= r2:
            return b_core(r)
        return MU0 * ni * (ro * ro - r * r) / (ro * ro - r2 * r2) / (2 * math.pi * r)

    opts = dict(epsabs=0, epsrel=1e-11, limit=200)

    def a_z(r):
        pts = [x for x in (r1, r2) if r < x < ro]
        return integrate.quad(b_theta, r, ro, points=pts or None, **opts)[0]

    s1, s2 = math.pi * (r1**2 - ri**2), math.pi * (ro**2 - r2**2)
    i1 = integrate.quad(lambda r: a_z(r) * 2 * math.pi * r, ri, r1, **opts)[0]
    i2 = integrate.quad(lambda r: a_z(r) * 2 * math.pi * r, r2, ro, **opts)[0]
    return l_z * (n / s1 * i1 - n / s2 * i2)


MU_RI, J_S = 3000.0, 1.6  # the B-H law of this case (README)


def parameters(inp: dict) -> dict:
    """Reference parameters from the tool input: radii, wedge angle, turns, depth; the B-H table
    must sample the law above (checked to 1e-12). The model (custom-model rules: shapes nest or
    touch, never cross) is the outer winding circle, the core as a C-shaped polygon (outer and
    inner arc, open at the gap), the gap wedge, the inner winding as a polygon on the core's
    inner arc and the hole circle: the radii are the vertex radii, the wedge angle that of the
    gap polygon."""
    m = inp["model"]
    shapes = {s["name"]: s for s in m["shapes"]}
    radii = [math.hypot(*v) for v in shapes["core"]["vertices"]]
    r1, r2 = min(radii), max(radii)
    assert all(abs(r - r1) <= 1e-12 or abs(r - r2) <= 1e-12 for r in radii)
    assert all(abs(math.hypot(*v) - r1) <= 1e-12 for v in shapes["inner_winding"]["vertices"])
    angles = sorted(math.atan2(v[1], v[0]) for v in shapes["gap"]["vertices"])
    theta = angles[-1] - angles[0]
    steel = next(x for x in m["materials"] if x["name"] == "steel")
    for h, b in steel["bh_curve"]:
        assert abs(b - b_of_h(h, MU_RI, J_S)) <= 1e-12 * max(b, 1e-300)
    turns = {c["name"]: c["turns"] for c in m["conductors"]}
    assert turns["inner"] == turns["outer"]
    return dict(r_i=shapes["hole"]["radius"], r1=r1, r2=r2, r_o=shapes["outer_winding"]["radius"],
                theta_g=theta, turns=turns["inner"], mu_ri=MU_RI, j_s=J_S,
                l_z=m["model_kind"]["length_z"])


def compute(inp: dict) -> dict:
    p = parameters(inp)
    out = []
    for i in inp["bh_currents"]:
        lam = linkage(p, i)
        d = 1e-4 * i
        l_diff = (linkage(p, i + d) - linkage(p, i - d)) / (2 * d)
        out.append({"i_a": i, "flux_linkage_wb": lam, "l_apparent_h": lam / i, "l_differential_h": l_diff})
    # Shaped like the field2d_extract_rl result (one coil).
    return {"inductance_curves": [{"points": out}]}


if __name__ == "__main__":
    # Nested quadratures at 1e-11 and brentq; the central difference error is O(1e-8):
    # 1e-6 is slack for the stored values.
    oracle_util.run(__file__, compute, rel_tol=1e-6, abs_tol=1e-15)
