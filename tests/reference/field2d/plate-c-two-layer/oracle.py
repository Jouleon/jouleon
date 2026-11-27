#!/usr/bin/env python3
"""Oracle for field2d/plate-c-two-layer: 1/C' = Σ ∫dy/(ε(y)·w) by quadrature over the layers (series capacitance).

Usage: python3 tests/reference/field2d/plate-c-two-layer/oracle.py  (exit 0 = case.json agrees)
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
    w = inp["geometry"]["width"]
    inv_c = 0.0
    for layer in inp["geometry"]["layers"]:
        eps = fo.EPS0 * layer["eps_r"]
        v, _ = integrate.quad(lambda y, eps=eps: 1 / (eps * w), 0, layer["thickness"], epsabs=0, epsrel=1e-13)
        inv_c += v
    assert inp["side_boundary"] == "neumann"  # uniform field only with insulating sides
    return {"c_matrix_f_per_m": [[1 / inv_c]]}


if __name__ == "__main__":
    # quadrature of a constant: exact up to rounding
    oracle_util.run(__file__, compute, rel_tol=1e-9)
