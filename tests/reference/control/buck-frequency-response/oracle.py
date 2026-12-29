#!/usr/bin/env python3
"""Oracle for control/buck-frequency-response: duty cycle to output voltage of a synchronous buck.

Both switches have the same on-resistance r, so the circuit behind the switch node is linear and does not
change over the period: v_out = H(s)·v_sw,source. A small sine in the duty cycle (compared with a sawtooth
at the edge) moves the falling edge; its part at the frequency of the sine is V_in·d for every frequency.
So v_out/d = V_in·Z/(r + jωL + Z) with Z = R ∥ 1/(jωC), without a delay.

Usage: python3 tests/reference/control/buck-frequency-response/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    el = {s["name"]: s.get("params", {}) for s in inp["project"]["study"]["schematic"]["symbols"]}
    v_in = el["V_in"]["waveform"]["Dc"]["value"]
    r, l_, c, load = el["HS"]["r_on"], el["L"]["l"], el["C"]["c"], el["R_load"]["r"]
    assert el["LS"]["r_on"] == r
    f = np.geomspace(inp["f_min"], inp["f_max"], inp["points"])
    s = 2j * np.pi * f
    z = 1 / (1 / load + s * c)
    h = v_in * z / (r + s * l_ + z)
    phase = np.degrees(np.unwrap(np.angle(h)))
    return {"f_hz": list(f), "curves": [{"db": list(20 * np.log10(abs(h))), "phase_deg": list(phase)}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
