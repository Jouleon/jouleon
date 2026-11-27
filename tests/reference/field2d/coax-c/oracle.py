#!/usr/bin/env python3
"""Oracle for field2d/coax-c: C' = 1/∫dr/(2π·ε·r) by quadrature (series of thin cylindrical shells).

Usage: python3 tests/reference/field2d/coax-c/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402
from scipy import integrate  # noqa: E402


def compute(inp: dict) -> dict:
    a, b = inp["geometry"]["r_inner"], inp["geometry"]["r_outer"]
    eps = fo.EPS0 * inp["materials"]["eps_r"]
    inv_c, _ = integrate.quad(lambda r: 1 / (2 * math.pi * eps * r), a, b, epsabs=0, epsrel=1e-13)
    c = 1 / inv_c
    assert abs(c / fo.coax_c(a, b, inp["materials"]["eps_r"]) - 1) < 1e-12
    return {"c_matrix_f_per_m": [[c]]}


if __name__ == "__main__":
    # quadrature to 1e-13; 1e-9 is rounding slack
    oracle_util.run(__file__, compute, rel_tol=1e-9)
