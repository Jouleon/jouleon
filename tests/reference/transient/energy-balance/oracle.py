#!/usr/bin/env python3
"""Oracle for transient/energy-balance: buck with R_on, R_L and ESR, power balance per period.

Route: exact PSS (transient_oracle.py); every power is a separate quad integral of v·i or R·i²
over the exact waveform. The residual P_in − P_out − Σ losses is evaluated as a self-check of
energy conservation in the oracle itself (~1e-13 W).

Usage: python3 tests/reference/transient/energy-balance/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    r = to.buck_pss(to.buck_from_input(inp))
    lo = r["losses"]
    total = sum(lo.values())
    residual = r["p_in"] - r["p_out"] - total
    print(f"oracle residual {residual:.3e} W (P_in {r['p_in']:.6g} W)")
    assert abs(residual) < 1e-10 * r["p_in"]
    return {
        "power": {"p_in_w": r["p_in"], "p_out_w": r["p_out"], "energy_residual_w": residual},
        "losses": {"high_side": {"conduction_w": lo["high_side"], "switching_w": 0.0},
                   "low_side": {"conduction_w": lo["low_side"], "switching_w": 0.0},
                   "inductor_w": lo["inductor"], "esr_w": lo["esr"], "total_w": total},
    }


if __name__ == "__main__":
    # quad on the exact solution: ~1e-13 relative; 1e-9 is rounding slack. abs 1e-9 W for the
    # residual and the zero switching terms (expected 0).
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
