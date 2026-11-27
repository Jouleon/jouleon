#!/usr/bin/env python3
"""Oracle for field2d/two-conductor-cmatrix: gap capacitances by quadrature, Maxwell matrix from nodal charges of the two excitations.

Usage: python3 tests/reference/field2d/two-conductor-cmatrix/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402
import numpy as np  # noqa: E402
from scipy import integrate  # noqa: E402


def compute(inp: dict) -> dict:
    g, m = inp["geometry"], inp["materials"]

    def gap(r1, r2, eps_r):
        v, _ = integrate.quad(lambda r: 1 / (2 * math.pi * fo.EPS0 * eps_r * r), r1, r2, epsabs=0, epsrel=1e-13)
        return 1 / v

    c1 = gap(g["r_inner"], g["r_shell_inner"], m["eps_r_gap1"])
    c2 = gap(g["r_shell_outer"], g["r_ground"], m["eps_r_gap2"])
    # charges on conductors (rod, shell) for unit potential on one conductor, others grounded:
    # Q_rod = c1·(v_rod − v_shell), Q_shell = c1·(v_shell − v_rod) + c2·v_shell
    cm = np.zeros((2, 2))
    for j in range(2):
        v = np.eye(2)[j]
        cm[:, j] = [c1 * (v[0] - v[1]), c1 * (v[1] - v[0]) + c2 * v[1]]
    assert np.allclose(cm, cm.T, rtol=1e-14) and np.all(np.diag(cm) > 0) and cm[0, 1] < 0
    assert np.all(cm.sum(axis=1) >= -1e-25)  # row sums >= 0 (row 0 exactly 0: shielded rod)
    return {"c_matrix_f_per_m": cm.tolist()}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
