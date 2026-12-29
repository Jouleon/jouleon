#!/usr/bin/env python3
"""Oracle for transient/thyristor-half-wave-rl: single thyristor, R-L load, firing angle α.

i(θ) = V/|Z|·(sin(θ − φ) − sin(α − φ)·exp(−(θ − α)/tan φ)) from θ = ωt = α up to its next zero β, then 0
until 2π + α. The thyristor blocks a negative voltage from β until the source turns positive at 2π, so the
hold-off time is (2π − β)/ω. The current is checked with a numerical integration of L·di/dt = v − R·i.

Usage: python3 tests/reference/transient/thyristor-half-wave-rl/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from scipy import integrate, optimize  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v, f = el["V1"]["waveform"]["amplitude"], el["V1"]["waveform"]["f"]
    r, l_, alpha = el["R1"]["r"], el["L1"]["l"], el["T1"]["firing"]["alpha"]
    w = 2 * math.pi * f
    z, phi = math.hypot(r, w * l_), math.atan2(w * l_, r)

    def on(th):
        return v / z * (math.sin(th - phi) - math.sin(alpha - phi) * math.exp(-(th - alpha) / math.tan(phi)))

    beta = optimize.brentq(on, math.pi, 2 * math.pi, xtol=1e-14)

    def i(t):
        th = w * t % (2 * math.pi)
        return on(th) if alpha <= th <= beta else 0.0

    sol = integrate.solve_ivp(lambda th, y: [(v * math.sin(th) - r * y[0]) / (w * l_)], (alpha, beta), [0.0],
                              rtol=1e-11, atol=1e-11, dense_output=True)
    for th in (0.5 * (alpha + beta), 0.9 * beta):
        assert abs(sol.sol(th)[0] - on(th)) < 1e-7
    assert abs(sol.y[0][-1]) < 1e-7
    hold_off = (2 * math.pi - beta) / w
    # One turn-off per period, all with the same hold-off time.
    violations = 0 if hold_off >= el["T1"]["t_q"] else math.floor((inp["t_stop"] * w - beta) / (2 * math.pi)) + 1
    return {"samples": {"i": [i(t) for t in inp["sample_times"]]},
            "thyristors": [{"violations": violations, "hold_off_s": hold_off}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
