#!/usr/bin/env python3
"""Oracle for losses/dowell-delta1-m3: Dowell F_R at Δ = 1 and Δ = 0.05, m = 3
(../dowell_delta1_oracle.py: complex Dowell form, real form and a 1D diffusion solve).

Usage: python3 tests/reference/losses/dowell-delta1-m3/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import dowell_delta1_oracle as dd  # noqa: E402
import oracle_util  # noqa: E402

compute = dd.compute

if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
