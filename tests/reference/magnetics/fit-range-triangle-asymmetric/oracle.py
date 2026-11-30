#!/usr/bin/env python3
"""Oracle for magnetics/fit-range-triangle-asymmetric: equivalent ramp frequencies of a triangular flux by iGSE loss
equivalence with a symmetric triangle, the fit-range warnings and the closed-form core loss
(see ../triangle_fit_oracle.py). Standard library only.

Usage: python3 tests/reference/magnetics/fit-range-triangle-asymmetric/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "magnetics"), str(_ref)]
import oracle_util  # noqa: E402
import triangle_fit_oracle as tfo  # noqa: E402


def compute(inp: dict) -> dict:
    case = oracle_util.load_case(__file__)
    return tfo.compute(inp, [w for w in case["expect_warnings"] if w != "fit range"])


if __name__ == "__main__":
    # Bisection to 200 halvings of the log interval and closed-form powers: 1e-12 relative.
    oracle_util.run(__file__, compute, rel_tol=1e-12)
