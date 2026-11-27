#!/usr/bin/env python3
"""Oracle for thermal/shared-heatsink-runaway: the coupled shared-sink model; the spectral radius
of the loop gain is >= 1, so the oracle must raise (the case expects a tool error).

Model and derivation: thermal_oracle.shared_sink_coupled and README.md.

Usage: python3 tests/reference/thermal/shared-heatsink-runaway/oracle.py  (exit 0 = case.json agrees)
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
