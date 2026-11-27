#!/usr/bin/env python3
"""Oracle for thermal/shared-heatsink-coupled: electro-thermal fixed point of several devices on
one heat sink, solved exactly as a linear system (losses are affine in T_j).

Model and derivation: thermal_oracle.shared_sink_coupled and README.md.

Usage: python3 tests/reference/thermal/shared-heatsink-coupled/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402

if __name__ == "__main__":
    # Linear solve vs. stored values: 1e-10 relative covers LU rounding.
    oracle_util.run(__file__, th.shared_sink_coupled, rel_tol=1e-10, abs_tol=1e-12)
