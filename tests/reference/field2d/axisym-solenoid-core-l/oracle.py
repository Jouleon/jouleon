#!/usr/bin/env python3
"""Oracle for field2d/axisym-solenoid-core-l: inductance of a long solenoid on a high-μ core
(axisymmetric custom F2), closed form of ``axisym_solenoid.py``.

Usage: python3 tests/reference/field2d/axisym-solenoid-core-l/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

oracle_util.bootstrap(__file__)
import axisym_solenoid as sol  # noqa: E402


def compute(inp: dict) -> dict:
    model = inp["model"]
    assert inp["frequencies"] == [0.0]
    l = sol.inductance(sol.geometry(model), sol.mu_r_of(model))
    return {"results": [{"f_hz": 0.0, "l_matrix_h": [[l]]}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=0.0)
