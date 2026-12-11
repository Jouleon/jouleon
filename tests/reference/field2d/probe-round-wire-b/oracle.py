#!/usr/bin/env python3
"""Oracle for field2d/probe-round-wire-b: B of a round wire at points, from Ampère's law outside
and the Bessel solution inside, cross-checked by a power series and by Ampère's law on the
conductor surface.

Usage: python3 tests/reference/field2d/probe-round-wire-b/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import special

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def j1_series(z: complex) -> complex:
    """J1(z) = Σ (−1)^m (z/2)^(2m+1) / (m!·(m+1)!), independent of SciPy."""
    term = z / 2
    total = term
    for m in range(1, 60):
        term *= -(z / 2) ** 2 / (m * (m + 1))
        total += term
    return total


def b_phi(r: float, a: float, sigma: float, f: float) -> complex:
    """Azimuthal B in T at radius r for a current phasor of 1 A in +z (e^{jωt} convention)."""
    if r >= a:
        return fo.MU0 / (2 * math.pi * r)  # all of the current enclosed
    if f == 0:
        return fo.MU0 * r / (2 * math.pi * a * a)  # uniform J: enclosed current I·r²/a²
    k = (1 - 1j) / fo.skin_depth(f, sigma)
    ratio = special.jv(1, k * r) / special.jv(1, k * a)
    assert abs(ratio / (j1_series(k * r) / j1_series(k * a)) - 1) < 1e-12
    return fo.MU0 / (2 * math.pi * a) * ratio


def compute(inp: dict) -> dict:
    a, s = inp["geometry"]["radius"], inp["materials"]["sigma"]
    out = []
    for f in inp["frequencies"]:
        # Ampère's law on the surface: the inside solution meets μ0·I/(2πa) there.
        assert abs(b_phi(a * (1 - 1e-12), a, s, f) / (fo.MU0 / (2 * math.pi * a)) - 1) < 1e-9
        points = []
        for x, y in inp["points"]:
            r = math.hypot(x, y)
            b = complex(b_phi(r, a, s, f))
            bx, by = -b * y / r, b * x / r  # φ̂ = (−y, x)/r for a current in +z
            # The tool returns peak phasors at every frequency of a template (imaginary part 0 at DC).
            points.append({
                "b_x_re_t": bx.real, "b_x_im_t": bx.imag,
                "b_y_re_t": by.real, "b_y_im_t": by.imag,
                "b_abs_t": abs(b),
            })
        out.append({"points": points})
    return {"results": out}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-18)
