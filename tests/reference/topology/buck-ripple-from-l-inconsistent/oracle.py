#!/usr/bin/env python3
"""Oracle for topology/buck-ripple-from-l-inconsistent (expect_error): ripple from the inductance, then the first-principles
buck model of ../buck_oracle.py.

ΔI = (V_in − V_out)·D/(L·f_sw), D = V_out/V_in (ideal CCM volt-second balance), computed here
from L and passed to buck_oracle as i_ripple.

Usage: python3 tests/reference/topology/buck-ripple-from-l-inconsistent/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import buck_oracle  # noqa: E402,F401
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    v_in, v_out, l, f = inp["v_in"], inp["v_out"], inp["l"], inp["f_sw"]
    d_i = (v_in - v_out) * (v_out / v_in) / (l * f)
    if "i_ripple" in inp and abs(inp["i_ripple"] - d_i) > 1e-9 * max(d_i, 1.0):
        raise ValueError(f"i_ripple {inp['i_ripple']} A disagrees with ΔI(L) = {d_i} A")
    if d_i / 2 > inp["i_out"]:
        raise ValueError("DCM: ΔI/2 > I_out, outside the CCM model")
    args = {k: v for k, v in inp.items() if k != "l"}
    args["i_ripple"] = d_i
    out = buck_oracle.compute(args)
    out["i_ripple_a"] = d_i
    return out


if __name__ == "__main__":
    # Closed form vs. closed form (quadrature at 1e-13): 1e-9 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
