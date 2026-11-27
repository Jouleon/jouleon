#!/usr/bin/env python3
"""Oracle for field2d/laplace-manufactured: observed L2 and H1 orders of an own P1 solver (structured meshes).

Usage: python3 tests/reference/field2d/laplace-manufactured/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    # the manufactured solution is harmonic: u_xx = -π²u, u_yy = +π²u
    x, y, h = 0.3, 0.7, 1e-4
    u = lambda x, y: math.sin(math.pi * x) * math.sinh(math.pi * y) / math.sinh(math.pi)  # noqa: E731
    lap = (u(x + h, y) + u(x - h, y) + u(x, y + h) + u(x, y - h) - 4 * u(x, y)) / h**2
    assert abs(lap) < 1e-5, lap
    errs = [fo.laplace_manufactured_errors(round(1 / h)) for h in inp["h"]]
    return {
        "l2_order": math.log2(errs[-2][0] / errs[-1][0]),
        "h1_order": math.log2(errs[-2][1] / errs[-1][1]),
    }


if __name__ == "__main__":
    # The own solver gives 1.9989 and 0.9994 on the finest pair; theory says 2 and 1 for h → 0.
    # 0.02 leaves room for the pre-asymptotic remainder, far inside the case tolerance 0.2.
    oracle_util.run(__file__, compute, rel_tol=0.0, abs_tol=0.02)
