#!/usr/bin/env python3
"""Oracle for field2d/f6-sigma-t-fixed-point: DC electro-thermal fixed point of an insulated
round wire, solved in closed form (P' is affine in T) and cross-checked by a plain fixed-point
iteration of the same equations.

Usage: python3 tests/reference/field2d/f6-sigma-t-fixed-point/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402

T_REF = 20.0  # °C, reference temperature of σ20


def compute(inp: dict) -> dict:
    g, m, b = inp["geometry"], inp["materials"], inp["boundary"]
    r1, r2 = g["r_wire"], g["r_insulation"]
    l1, l2, h, t_amb = m["lambda_wire"], m["lambda_insulation"], b["h"], b["t_amb"]
    i, s20, alpha = inp["current_rms"], inp["sigma_20"], inp["alpha"]
    area = math.pi * r1 * r1
    # Thermal resistances per length (K·m/W) from the heat source to T_amb:
    r_conv = 1 / (2 * math.pi * r2 * h)
    r_ins = math.log(r2 / r1) / (2 * math.pi * l2)
    r_wire_mean = 1 / (8 * math.pi * l1)  # mean over the disk of q(r1² − r²)/(4λ1) = Q'/(8πλ1)
    r_wire_centre = 1 / (4 * math.pi * l1)
    r_th = r_conv + r_ins + r_wire_mean
    # P'(T) = I²/(σ(T)·A) = I²·(1 + α(T − 20))/(σ20·A), uniform DC current density.
    c = i * i * r_th / (s20 * area)  # K per unit of (1 + α(T − 20))
    t_mean = (t_amb + c * (1 - alpha * T_REF)) / (1 - c * alpha)  # needs c·α < 1 (no runaway)
    # cross-check by iteration (loop gain c·α < 1 → converges)
    x = t_amb
    for _ in range(2000):
        x = t_amb + i * i * (1 + alpha * (x - T_REF)) / (s20 * area) * r_th
    assert abs(x - t_mean) < 1e-10
    sigma = s20 / (1 + alpha * (t_mean - T_REF))
    r = 1 / (sigma * area)
    p = i * i * r
    t_centre = t_amb + p * (r_conv + r_ins + r_wire_centre)
    return {
        "electro_thermal": {
            "conductors": [{"t_mean_c": t_mean, "sigma_s_per_m": sigma}],
            "r_ohm_per_m": r,
            "loss_w_per_m": p,
        },
        "source_w_per_m": p,
        "points": [{"t_c": t_centre}],
        "region_mean_t_c": [{"t_c": t_mean}],
        "loop_gain": c * alpha,
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
