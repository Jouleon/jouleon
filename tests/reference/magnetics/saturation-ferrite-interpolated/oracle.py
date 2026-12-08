#!/usr/bin/env python3
"""Oracle for magnetics/saturation-ferrite-interpolated: b_max = |b_dc| + B̂ against
B_sat(t_core) of example-ferrite, the predicted warnings and the sine core loss (see ../saturation_oracle.py). Standard library only.

Usage: python3 tests/reference/magnetics/saturation-ferrite-interpolated/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "magnetics"), str(_ref)]
import saturation_oracle as so  # noqa: E402
import oracle_util  # noqa: E402

if __name__ == "__main__":
    case = oracle_util.load_case(__file__)
    so.check_warnings(case, so.compute(case["input"]))
    # Closed-form powers, one addition and a linear interpolation: 1e-12 relative.
    oracle_util.run(__file__, so.compute, rel_tol=1e-12)
