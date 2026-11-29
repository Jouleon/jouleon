#!/usr/bin/env python3
"""Oracle for transient/buck-ideal-ss: periodic steady state of an ideal synchronous buck.

Route: exact PSS of the piecewise-linear circuit (matrix exponentials, (I − Φ)·x0 = φ, quad
integrals; see transient_oracle.py), compared with the closed-form expected values of the case
using the case tolerances, which are the written error estimates of the closed forms (README).
The estimates themselves are asserted below.

Usage: python3 tests/reference/transient/buck-ideal-ss/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    bk = to.buck_from_input(inp)
    r = to.buck_pss(bk)
    v_out, d_i = bk.duty * bk.v_in, (bk.v_in - bk.duty * bk.v_in) * bk.duty / (bk.l * bk.f_sw)
    d_v = d_i / (8 * bk.f_sw * bk.c_out)
    # Error estimates of README ("Tolerances"), checked against the exact solution.
    est_i = d_v / (2 * (bk.v_in - v_out))
    est_v = 1 / (8 * bk.f_sw * bk.r_load * bk.c_out) + d_v / (bk.v_in - v_out)
    assert abs(r["i_l"]["pp"] / d_i - 1) <= est_i * 1.01, (r["i_l"]["pp"] / d_i - 1, est_i)
    assert abs(r["v_out"]["pp"] / d_v - 1) <= est_v, (r["v_out"]["pp"] / d_v - 1, est_v)
    print(f"estimates: dI rel {est_i:.2e} (exact {r['i_l']['pp'] / d_i - 1:+.2e}), "
          f"dV rel {est_v:.2e} (exact {r['v_out']['pp'] / d_v - 1:+.2e})")
    return {"signals": {k: to.stats(r[k]) for k in ("i_l", "v_out", "i_hs", "i_ls")}}


if __name__ == "__main__":
    to.run_with_case_tolerances(__file__, compute)
