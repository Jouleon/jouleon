#!/usr/bin/env python3
"""Oracle for transformer/designer-example-flux: the built-in example of the transformer
designer (issue #283): 8 : 4 turns on example-ee-core (A_e = 83 mm², l_e = 74 mm, ungapped)
with example-ferrite (μ_r = 2000), ±48 V rectangular for D = 0.8 at 100 kHz with ±5 A.

Closed forms (Erickson & Maksimović, 3rd ed., ch. 10 and 12):
- L_m = μ0·μ_r·N1²·A_e/l_e;
- volt-seconds: +V during D·T/2, so ΔB = V·D/(2·f·N1·A_e) and B̂ = ΔB/2 = V·D/(4·f·N1·A_e);
- I_rms,1 = I·√D, I_rms,2 = |ratio|·I_rms,1 = 2·I·√D (ampere-turn balance 8·1 + 4·(−2) = 0).

Usage: python3 tests/reference/transformer/designer-example-flux/oracle.py  (exit 0 = case.json agrees)
"""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import oracle_util  # noqa: E402

MU0 = 1.25663706212e-6
A_E, L_E, MU_R = 83e-6, 74e-3, 2000.0  # library data of example-ee-core / example-ferrite


def compute(inp: dict) -> dict:
    assert inp == {"example": True}
    n1, v, f, d, i = 8, 48.0, 100e3, 0.8, 5.0
    return {
        "l_m": MU0 * MU_R * n1 ** 2 * A_E / L_E,
        "b_peak": v * d / (4.0 * f * n1 * A_E),
        "windings": [{"i_rms": i * math.sqrt(d)}, {"i_rms": 2.0 * i * math.sqrt(d)}],
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-6)
