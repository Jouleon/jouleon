#!/usr/bin/env python3
"""Oracle for field2d/custom-round-wire-rdc: DC resistance per unit length of a round wire
drawn in the free geometry editor with an n-gon outline (`segments`).

At f = 0 the current density is uniform, so the P1 solution gives R' = 1/(σ·S) with the meshed
area S exactly, whatever the triangulation; S of the regular n-gon inscribed in the circle of
radius a is n/2·a²·sin(2π/n). The template `round_wire` uses the same 256-gon, so the custom
model and the template agree with this value to rounding (issue #279: custom geometry =
template to 1e-6). L' is checked against the round wire with a thin coaxial return,
μ0/(8π) + μ0/(2π)·ln(b/a) (internal + external inductance).

Usage: python3 tests/reference/field2d/custom-round-wire-rdc/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

MU0 = 1.25663706212e-6  # H/m, CODATA 2018


def compute(inp: dict) -> dict:
    model = inp["model"]
    s = {x["name"]: x for x in model["shapes"]}
    wire, gap = s["wire"], s["gap"]
    sigma = next(m for m in model["materials"] if m["name"] == wire["material"])["sigma"]
    a, b, n = wire["radius"], gap["radius"], wire["segments"]
    area = n / 2 * a * a * math.sin(2 * math.pi / n)
    l = MU0 / (8 * math.pi) + MU0 / (2 * math.pi) * math.log(b / a)
    return {"results": [{"f_hz": 0.0, "r_ohm_per_m": 1 / (sigma * area), "l_h_per_m": l}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=0.0)
