#!/usr/bin/env python3
"""Oracle for thermal/coupled-closed-form: buck model in topology/buck_oracle.py.

Usage: python3 tests/reference/thermal/coupled-closed-form/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import buck_oracle  # noqa: E402
import oracle_util  # noqa: E402

if __name__ == "__main__":
    # Closed form vs. closed form: 1e-9 relative is rounding slack.
    oracle_util.run(__file__, buck_oracle.compute, rel_tol=1e-9, abs_tol=1e-12)
