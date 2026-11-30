#!/usr/bin/env python3
"""Oracle for magnetics/dc-bias-buck-at-threshold: B_dc = L·I_out/(N·A_e) against ΔB/2, the predicted
warnings and the iGSE core loss (see ../dc_bias_oracle.py). Standard library only.

Usage: python3 tests/reference/magnetics/dc-bias-buck-at-threshold/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "magnetics"), str(_ref)]
import dc_bias_oracle as dbo  # noqa: E402
import oracle_util  # noqa: E402

if __name__ == "__main__":
    case = oracle_util.load_case(__file__)
    dbo.check_warnings(case, dbo.compute(case["input"]))
    # Closed-form powers and the Gamma function of k_i: 1e-12 relative.
    oracle_util.run(__file__, dbo.compute, rel_tol=1e-12)
