#!/usr/bin/env python3
"""Oracle for topology/half-bridge-dcdc-reverse: DC-DC half-bridge model in ../half_bridge_oracle.py.

Usage: python3 tests/reference/topology/half-bridge-dcdc-reverse/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import half_bridge_oracle  # noqa: E402
import oracle_util  # noqa: E402

if __name__ == "__main__":
    # Quadrature to 1e-13 and closed forms vs. stored values: 1e-9 relative is rounding slack.
    oracle_util.run(__file__, half_bridge_oracle.compute, rel_tol=1e-9, abs_tol=1e-12)
