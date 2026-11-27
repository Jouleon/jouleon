#!/usr/bin/env python3
"""Oracle for field2d/coaxial-coils-m: Neumann integral for the filaments, 12-point Gauss–Legendre averaging over both sections.

Usage: python3 tests/reference/field2d/coaxial-coils-m/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    c1, c2 = inp["coils"]
    m = fo.coil_m(c1, c2, fo.filament_m_neumann, 12)
    # self-checks: elliptic-integral form with another rule; centre filaments within 5 %
    m_ell = fo.coil_m(c1, c2, fo.filament_m_elliptic, 8)
    assert abs(m / m_ell - 1) < 1e-10, (m, m_ell)
    mid = lambda c, k: 0.5 * (c[k + "_min"] + c[k + "_max"])  # noqa: E731
    m_fil = c1["turns"] * c2["turns"] * fo.filament_m_elliptic(mid(c1, "r"), mid(c2, "r"), mid(c2, "z") - mid(c1, "z"))
    assert abs(m / m_fil - 1) < 0.05
    return {"results": [{"l_matrix_h": [[None, m], [m, None]]}]}


if __name__ == "__main__":
    # Neumann quad (1e-13) and Gauss-Legendre 12 vs 8 agree to ~1e-12
    oracle_util.run(__file__, compute, rel_tol=1e-9)
