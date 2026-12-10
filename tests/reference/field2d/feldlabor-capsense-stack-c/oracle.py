#!/usr/bin/env python3
"""Oracle for field2d/feldlabor-capsense-stack-c: Maxwell capacitance matrix of three stacked
plane electrodes with uniform field (series dielectric layers), C' = ε0·ε_r·w/d per layer.

Cross-check: the energy of the potential solution conductor = 1 V, top plate = 0 V, bottom plate =
0 V is ∫ε·E²/2 dA over both layers, which must equal C00/2.

Usage: python3 tests/reference/field2d/feldlabor-capsense-stack-c/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    shape = {s["name"]: s for s in m["shapes"]}
    eps_r = {x["name"]: x.get("eps_r", 1.0) for x in m["materials"]}
    w = shape["box"]["x1"] - shape["box"]["x0"]
    d_ip = shape["fr4"]["y1"] - shape["fr4"]["y0"]  # top plate to bottom plate
    d_w = shape["conductor"]["y0"] - shape["top_plate"]["y1"]  # conductor to top plate
    c_ip = fo.EPS0 * eps_r[shape["fr4"]["material"]] * w / d_ip
    c_p2 = fo.EPS0 * eps_r[shape["box"]["material"]] * w / d_w
    # energy at conductor 1 V, top plate 0 V: E = 1/d_w in the insulation layer only
    eps = fo.EPS0 * eps_r[shape["box"]["material"]]
    energy, _ = integrate.quad(lambda y: eps * (1 / d_w) ** 2 / 2 * w, 0, d_w, epsabs=0, epsrel=1e-13)
    assert abs(energy / (c_p2 / 2) - 1) < 1e-11
    return {"c_matrix_f_per_m": [[c_p2, -c_p2], [-c_p2, c_p2 + c_ip]]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
