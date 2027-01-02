#!/usr/bin/env python3
"""Oracle for thermal/resistor-heat: resistor with a linear temperature coefficient at a constant voltage that heats one
thermal resistance, solved as a quadratic equation (README.md).

Usage: python3 tests/reference/thermal/resistor-heat/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    project = inp["project"]
    parts = {s["name"]: s.get("params") for s in project["study"]["schematic"]["symbols"]}
    u = parts["V1"]["waveform"]["Dc"]["value"]
    r, alpha = parts["R1"]["r"], parts["R1"]["tc"]
    r_th = parts["Rth1"]["r_th"]
    t_a = project["thermal"]["t_ambient"]
    assert t_a == 25.0, "the reference temperature of the resistor (default 25 °C) is the ambient temperature"
    # alpha * theta^2 + theta - r_th * u^2 / r = 0
    theta = (-1 + math.sqrt(1 + 4 * alpha * r_th * u * u / r)) / (2 * alpha)
    return {"resistors": [{"t_c": t_a + theta, "loss_w": theta / r_th, "r_ohm": r * (1 + alpha * theta)}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute)
