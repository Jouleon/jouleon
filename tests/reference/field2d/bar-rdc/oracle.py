#!/usr/bin/env python3
"""Oracle for field2d/bar-rdc: finite-volume solve of the potential in the bar (cell network), no R = l/(σA).

Usage: python3 tests/reference/field2d/bar-rdc/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402
import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402


def compute(inp: dict) -> dict:
    g, s = inp["geometry"], inp["materials"]["sigma"]
    length, width, t = g["length"], g["width"], g["thickness"]
    nx, ny = 40, 7
    dx, dy = length / nx, width / ny
    gx, gy = s * dy * t / dx, s * dx * t / dy  # conductances between neighbouring cells
    idx = np.arange(nx * ny).reshape(nx, ny)
    a = sp.lil_matrix((nx * ny, nx * ny))
    b = np.zeros(nx * ny)
    for i in range(nx):
        for j in range(ny):
            k = idx[i, j]
            for di, dj, gg in ((1, 0, gx), (-1, 0, gx), (0, 1, gy), (0, -1, gy)):
                ii, jj = i + di, j + dj
                if 0 <= jj < ny and 0 <= ii < nx:
                    a[k, k] += gg
                    a[k, idx[ii, jj]] -= gg
                elif ii < 0 or ii >= nx:  # end face, half-cell to the electrode
                    a[k, k] += 2 * gx
                    b[k] += 2 * gx * (1.0 if ii < 0 else 0.0)
                # j out of range: insulated side, no flux
    v = spla.spsolve(a.tocsr(), b)
    i_in = float(np.sum(2 * gx * (1.0 - v[idx[0, :]])))
    r = 1.0 / i_in
    assert abs(r / (length / (s * width * t)) - 1) < 1e-10  # closed form as self-check
    return {"r_ohm": r, "power_w": inp["current"] ** 2 * r}


if __name__ == "__main__":
    # The uniform field is exact in the cell network; only sparse-LU rounding remains (~1e-13).
    oracle_util.run(__file__, compute, rel_tol=1e-9)
