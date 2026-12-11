#!/usr/bin/env python3
"""Oracle for field2d/probe-custom-two-wire-b: B of a go and return wire at sensor points inside
a circular flux wall (A = 0), from line currents and their images, cross-checked by a numerical
derivative of the vector potential and by A = 0 on the wall.

Usage: python3 tests/reference/field2d/probe-custom-two-wire-b/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def sources(inp: dict) -> tuple[list[tuple[float, float, float]], float]:
    """Line currents (x, y, I in A) of 1 A in the coil with their images, and the wall radius."""
    shapes = {s["name"]: s for s in inp["model"]["shapes"]}
    wall = shapes[inp["model"]["boundary_conditions"][0]["on"]["shape"]]
    assert wall["center"] == [0.0, 0.0]
    big_r = wall["radius"]
    out = []
    for c in inp["model"]["conductors"]:
        i = 1.0 if c["direction"] == "positive" else -1.0
        for name in c["shapes"]:
            x, y = shapes[name]["center"]
            d2 = x * x + y * y
            out.append((x, y, i))
            # Image in the circle r = R: −I at c·R²/|c|² makes A constant on the circle.
            out.append((x * big_r**2 / d2, y * big_r**2 / d2, -i))
    return out, big_r


def a_z(src, x: float, y: float) -> float:
    """A_z in Wb/m up to a constant: −μ0·I/(2π)·ln(distance) per line current."""
    return sum(-fo.MU0 * i / (2 * math.pi) * math.log(math.hypot(x - sx, y - sy)) for sx, sy, i in src)


def b_field(src, x: float, y: float) -> tuple[float, float]:
    """B in T: μ0·I/(2π·d²)·(−(y − y0), x − x0) per line current in +z."""
    bx = by = 0.0
    for sx, sy, i in src:
        d2 = (x - sx) ** 2 + (y - sy) ** 2
        bx += -fo.MU0 * i / (2 * math.pi) * (y - sy) / d2
        by += fo.MU0 * i / (2 * math.pi) * (x - sx) / d2
    return bx, by


def compute(inp: dict) -> dict:
    src, big_r = sources(inp)
    # A is constant on the wall (the images do their job).
    ring = [a_z(src, big_r * math.cos(t), big_r * math.sin(t)) for t in (0.0, 0.7, 1.9, 3.3, 5.1)]
    assert max(ring) - min(ring) < 1e-18
    a_wall = ring[0]
    points = []
    for x, y in inp["points"]:
        bx, by = b_field(src, x, y)
        h = 1e-7  # B = (dA/dy, −dA/dx) by central differences
        assert abs((a_z(src, x, y + h) - a_z(src, x, y - h)) / (2 * h) - bx) < 1e-7 * math.hypot(bx, by)
        assert abs(-(a_z(src, x + h, y) - a_z(src, x - h, y)) / (2 * h) - by) < 1e-7 * math.hypot(bx, by)
        points.append({
            "a_z_wb_per_m": a_z(src, x, y) - a_wall,
            "b_x_t": bx, "b_y_t": by, "b_abs_t": math.hypot(bx, by),
            # f > 0: the same field in phase with the current (see README.md for the bound).
            "b_x_re_t": bx, "b_y_re_t": by, "b_x_im_t": 0.0, "b_y_im_t": 0.0,
        })
    entry = {"points": points, "coils": [{"points": points}]}
    return {"results": [entry for _ in inp["frequencies"]]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-18)
