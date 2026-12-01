#!/usr/bin/env python3
"""Oracle for mission/rainflow-astm-e1049: the worked rainflow example of ASTM E1049-85.

Route: an independent implementation of the standard's §5.4.4 step list
(mission_oracle.rainflow_astm), plus the standard's own result table as a check: ranges
3 / 4 / 6 / 8 / 9 with 0.5 / 1.5 / 0.5 / 1.0 / 0.5 cycles.

Usage: python3 tests/reference/mission/rainflow-astm-e1049/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import mission_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402

ASTM_TABLE = {3.0: 0.5, 4.0: 1.5, 6.0: 0.5, 8.0: 1.0, 9.0: 0.5}  # ASTM E1049-85, Fig. 6(d)


def compute(inp: dict) -> dict:
    cycles = mo.rainflow_astm(inp["series"])
    hist = defaultdict(float)
    for c in cycles:
        hist[c["range"]] += c["count"]
    assert dict(hist) == ASTM_TABLE, dict(hist)
    return {"cycles": cycles}


if __name__ == "__main__":
    # Exact small-integer arithmetic.
    oracle_util.run(__file__, compute, rel_tol=0.0, abs_tol=1e-15)
