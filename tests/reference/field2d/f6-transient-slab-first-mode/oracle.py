#!/usr/bin/env python3
"""Oracle for field2d/f6-transient-slab-first-mode: transient F6, plane slab of thickness L
between two faces held at T_b, uniform initial temperature T_b + θ0, no source, insulated
sides (1D problem).

Fourier series (Carslaw & Jaeger, Conduction of Heat in Solids, 2nd ed., §3.3):
θ(x, t) = Σ_{n odd} 4θ0/(nπ)·sin(nπx/L)·e^{−n²t/τ1},  τ1 = L²/(π²·a),  a = λ/(ρc).
Maximum (at x = L/2): Σ_{n odd} 4θ0/(nπ)·(−1)^((n−1)/2)·e^{−n²t/τ1}; mean over the slab:
Σ_{n odd} 8θ0/(n²π²)·e^{−n²t/τ1}. Summed to n = 2001 (terms below 1e-300 at the stored
times). At t ≥ τ1 the first mode carries all but e^{−8} ≈ 3e-4 of the value. No Jouleon.

Usage: python3 tests/reference/field2d/f6-transient-slab-first-mode/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    (mat,) = m["materials"]
    (shape,) = m["shapes"]
    length = abs(shape["x1"] - shape["x0"])
    a = mat["lambda"] / mat["rho_c"]
    tau1 = length**2 / (math.pi**2 * a)
    t_b = {b["condition"]["t"] for b in m["boundary_conditions"]}
    (t_b,) = t_b
    tr = inp["transient"]  # field2d_thermal, template custom, transient options
    theta0 = tr["t_initial"] - t_b
    dt, steps = tr["dt"], tr["steps"]
    t_max, t_mean = [], []
    for k in range(steps + 1):
        t = k * dt
        if t == 0:
            t_max.append(t_b + theta0)
            t_mean.append(t_b + theta0)
            continue
        smax = sum(4 * theta0 / (n * math.pi) * (-1) ** ((n - 1) // 2) * math.exp(-n * n * t / tau1)
                   for n in range(1, 2002, 2))
        smean = sum(8 * theta0 / (n * n * math.pi**2) * math.exp(-n * n * t / tau1) for n in range(1, 2002, 2))
        t_max.append(t_b + smax)
        t_mean.append(t_b + smean)
    # Shaped like the field2d_thermal transient result (every sample kept: max_points > steps).
    return {"transient": {"t_max_c": t_max, "region_mean_t_c": [{"t_c": t_mean}]},
            "derived": {"tau1_s": tau1}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=1e-12)
