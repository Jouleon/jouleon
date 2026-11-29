#!/usr/bin/env python3
"""Oracle for field2d/busbar-ac: R'(f) and L'(f) of a 10 mm × 2 mm copper busbar with a
coaxial return circle (A_z = 0) of radius 50 mm.

Route (independent of FEM): volume integral equation of the bar current density
(`busbar_vie.py`: piecewise-constant J on a graded tensor grid, exact cell integrals of the
log kernel, Dirichlet image of the return circle), three grids (24×8, 48×16, 96×32 quarter
cells), observed order checked (2 ± 0.25) and Richardson-extrapolated (order 2). DC: R' =
1/(σ·w·t) and L' = μ0/(2π)·ln(R/g) with Grover's geometric mean distance g of a rectangle,
cross-checked against the VIE with a uniform current (≤ 1e-4).

Usage: python3 tests/reference/field2d/busbar-ac/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import busbar_vie as vie  # noqa: E402
import oracle_util  # noqa: E402

LEVELS = [(24, 8), (48, 16), (96, 32)]
BETA = (3.0, 2.0)  # grading of the x and y cells (sinh map), fixed for all levels


def ln_gmd_rectangle(b: float, c: float) -> float:
    """ln g of a b × c rectangle from itself (Grover, Inductance Calculations, 1946, ch. 3):
    ln g = ln√(b² + c²) − (b²/12c²)·ln(1 + c²/b²) − (c²/12b²)·ln(1 + b²/c²)
           + (2b/3c)·atan(c/b) + (2c/3b)·atan(b/c) − 25/12."""
    return (0.5 * math.log(b * b + c * c)
            - b * b / (12 * c * c) * math.log(1 + c * c / (b * b))
            - c * c / (12 * b * b) * math.log(1 + b * b / (c * c))
            + 2 * b / (3 * c) * math.atan(c / b) + 2 * c / (3 * b) * math.atan(b / c)
            - 25.0 / 12.0)


def richardson(q: list[float], what: str) -> float:
    p = math.log2((q[0] - q[1]) / (q[1] - q[2]))
    assert 1.75 < p < 2.25, (what, p, q)
    ext = q[2] + (q[2] - q[1]) / 3.0
    print(f"  {what}: levels {[f'{x:.9g}' for x in q]}, order {p:.2f}, "
          f"Richardson {ext:.9g} (last correction {abs(ext / q[2] - 1):.1e})")
    return ext


def compute(inp: dict) -> dict:
    g, m = inp["geometry"], inp["materials"]
    w, t, rr, sigma = g["width"], g["thickness"], g["r_return"], m["sigma"]
    assert m.get("mu_r", 1.0) == 1.0
    freqs = inp["frequencies"]
    ac = [f for f in freqs if f > 0]
    zs, ldc = [], []
    for nx, ny in LEVELS:
        k, area = vie.kernel(w, t, rr, nx, ny, *BETA)
        zs.append(vie.impedances(k, area, sigma, ac))
        ldc.append(vie.dc_inductance(k, area))
    r_dc = 1.0 / (sigma * w * t)
    l_dc = vie.MU0 / (2 * math.pi) * (math.log(rr) - ln_gmd_rectangle(w, t))
    l_dc_vie = richardson(ldc, "DC L' (VIE, uniform J)")
    assert abs(l_dc_vie / l_dc - 1) < 1e-4, (l_dc_vie, l_dc)
    out, i_ac = [], 0
    for f in freqs:
        if f == 0:
            out.append({"r_ohm_per_m": r_dc, "l_h_per_m": l_dc})
            continue
        om = 2 * math.pi * f
        r = richardson([z[i_ac].real for z in zs], f"R' at {f:g} Hz")
        l = richardson([z[i_ac].imag / om for z in zs], f"L' at {f:g} Hz")
        print(f"    F_R = {r / r_dc:.6f}, t/δ = {t / math.sqrt(2 / (om * vie.MU0 * sigma)):.2f}")
        out.append({"r_ohm_per_m": r, "l_h_per_m": l})
        i_ac += 1
    return {"results": out}


if __name__ == "__main__":
    # Case values = this oracle's Richardson values (rounded); a second grading (β = 5, 3)
    # agrees within 2e-6 (README), so 2e-5 is slack for NumPy/BLAS differences.
    oracle_util.run(__file__, compute, rel_tol=2e-5)
