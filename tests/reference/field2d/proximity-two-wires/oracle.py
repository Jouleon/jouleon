#!/usr/bin/env python3
"""Oracle for field2d/proximity-two-wires: multipole/Bessel series with 60 terms, limit checks.

Usage: python3 tests/reference/field2d/proximity-two-wires/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    a, d = inp["geometry"]["radius"], inp["geometry"]["distance"]
    s = inp["materials"]["sigma"]
    out = []
    for f in inp["frequencies"]:
        r = fo.two_wire_series(a, d, s, f, n_terms=60)["r_per_m"]
        r_iso = 2 * fo.round_wire_z(a, s, f).real
        # far apart → two isolated wires; proximity factor ≈ 1 + 2(a/d)² (skin limit expansion)
        r_far = fo.two_wire_series(a, 1.0, s, f, n_terms=20)["r_per_m"]
        assert abs(r_far / r_iso - 1) < 5e-6
        # proximity raises R, but less than the δ → 0 factor (d/2a)/√((d/2a)² − 1)
        assert 1 < r / r_iso < fo.two_wire_skin_limit_factor(a, d)
        out.append({"r_ohm_per_m": r})
    # approach to the skin-depth limit at a/δ ≈ 96
    hf = fo.two_wire_series(a, d, s, 4e7, n_terms=60)["r_per_m"] / (2 * fo.round_wire_z(a, s, 4e7).real)
    assert abs(hf / fo.two_wire_skin_limit_factor(a, d) - 1) < 1e-2
    return {"results": out}


if __name__ == "__main__":
    # the case values used 40 terms; 60 terms agree to rounding (series converges like (a/d)^2n)
    oracle_util.run(__file__, compute, rel_tol=1e-9)
