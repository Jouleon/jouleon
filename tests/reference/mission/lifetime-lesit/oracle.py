#!/usr/bin/env python3
"""Oracle for mission/lifetime-lesit: LESIT cycles to failure and the Miner sum of a cycle
list (Held et al. 1997; Miner 1945), lifetime_oracle.lesit / miner. By hand
N_f(60 K, 80 °C) = 302500·60^−5.039·exp(9.89e-20/(1.380649e-23·353.15)) ≈ 2.137e5.

Usage: python3 tests/reference/mission/lifetime-lesit/oracle.py  (exit 0 = case.json agrees)
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import lifetime_oracle as lo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    cyc = inp["cycles"]
    r = lo.miner(cyc, lo.lesit, inp["duration_s"])
    r["n_f"] = [lo.lesit(c["range"], c["mean"]) for c in cyc]
    return r


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
