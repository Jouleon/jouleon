#!/usr/bin/env python3
"""Oracle for field2d/feldlabor-wire-band-c: C' = 2π·ε0·ε_r/ln(b/a), cross-checked by the field
energy W' = ∫ε·E²/2·2πr dr with E = λ/(2π·ε·r) at 1 V (W' = C'·V²/2).

Usage: python3 tests/reference/field2d/feldlabor-wire-band-c/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    radius = {s["name"]: s["radius"] for s in m["shapes"]}
    a, b = radius["conductor"], radius["insulation"]
    eps_r = next(x["eps_r"] for x in m["materials"] if "eps_r" in x)
    v = next(e["voltage"] for e in m["electrodes"] if not e.get("ground"))
    c = fo.coax_c(a, b, eps_r)
    eps = fo.EPS0 * eps_r
    lam = c * v  # C/m
    w, _ = integrate.quad(lambda r: eps * (lam / (2 * math.pi * eps * r)) ** 2 / 2 * 2 * math.pi * r, a, b, epsabs=0, epsrel=1e-13)
    assert abs(w / (0.5 * c * v * v) - 1) < 1e-11
    return {"c_matrix_f_per_m": [[c]], "energy_j_per_m": [w]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
