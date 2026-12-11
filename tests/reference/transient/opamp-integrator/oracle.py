#!/usr/bin/env python3
"""Oracle for transient/opamp-integrator: inverting integrator with an ideal amplifier.

Route: the circuit as a differential-algebraic system without the virtual-ground shortcut: the
amplifier has a large but finite gain A (v_out = −A·v_n), which leaves the state equation of the
capacitor voltage; solve_ivp (Radau, rtol 1e-12) for A = 1e12 and A = 1e14 shows the limit, and
the ideal ramp −V·t/(R·C) is the self-check.

Usage: python3 tests/reference/transient/opamp-integrator/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402


def finite_gain(v: float, r: float, c: float, gain: float, ts: np.ndarray) -> np.ndarray:
    """v_out(t) for v_out = −A·v_n. State u = v_n − v_out (capacitor voltage), so
    v_n = u/(1 + A), and C·du/dt = (V − v_n)/R (no current into the amplifier input)."""
    a = np.array([[-1.0 / (r * c * (1.0 + gain))]])
    b = np.array([v / (r * c)])
    u = to.ivp_linear(a, b, [0.0], ts).y[0]
    return -gain * u / (1.0 + gain)


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v, r, c = el["V1"]["v"], el["R1"]["r"], el["C1"]["c"]
    ts = np.array(inp["sample_times"], float)
    ideal = -v * ts / (r * c)
    hi, lo = finite_gain(v, r, c, 1e14, ts), finite_gain(v, r, c, 1e12, ts)
    # The finite-gain error is t/(2·R·C·A) relative: 1e-12 for A = 1e12 at t = 2 ms.
    assert np.allclose(lo, ideal, rtol=1e-10, atol=1e-13)
    assert np.allclose(hi, ideal, rtol=1e-10, atol=1e-13)
    n = len(ts)
    return {"samples": {
        "v_out": list(ideal),
        "v_n": [0.0] * n,
        # The amplifier output takes the input current V/R (n_plus → n_minus = into the output).
        "i_out": [v / r] * n,
        "i_in": [-v / r] * n,
    }}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
