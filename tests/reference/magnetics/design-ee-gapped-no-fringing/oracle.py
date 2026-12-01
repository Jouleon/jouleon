#!/usr/bin/env python3
"""Oracle for magnetics/design-ee-gapped-no-fringing: the magnetics designer on a format-8 project.

Route: ../design_oracle.py (reluctance model with McLyman fringing evaluated in cm, IEC 60205
toroid constants from the dimensions, iGSE closed form, Dowell equivalent foil with ρ(T) and the
triangle series to n = 4000, McLyman ΔT = 450·ψ^0.826 with ψ in W/cm², brentq fixed point).
Also prints the relative difference of the code's documented truncation (64 harmonics, tail at
F_R(65·f)) to the exact series, which the p_winding tolerance must cover. No Jouleon.

Usage: python3 tests/reference/magnetics/design-ee-gapped-no-fringing/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import design_oracle as do  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    out = do.evaluate(**do.project_inputs(inp["project"]))
    print(f"  64-harmonic truncation vs. exact series: {out['_tail_model_rel']:+.2e} of p_winding")
    # magnetics_design (action evaluate) returns the design result under /result.
    return {"result": out}


if __name__ == "__main__":
    # Closed forms at rounding, brentq xtol 1e-12 K, series remainder < 1e-9: 1e-8 is slack
    # for the stored values (the case tolerances add the code's truncation, see README).
    oracle_util.run(__file__, compute, rel_tol=1e-8, abs_tol=1e-12)
