#!/usr/bin/env python3
"""Oracle for mission/lifetime-bayerer-miner: Bayerer / CIPS 2008 cycles to failure of a
rainflow-counted T_j history and their Miner sum. Route: lifetime_oracle.rainflow_repeating
on the series (the tool counts one pass of the repeated history by default) and lifetime_oracle.bayerer
with T_min + 273 and I, V/100, D in µm as published.

Usage: python3 tests/reference/mission/lifetime-bayerer-miner/oracle.py  (exit 0 = case.json agrees)
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import lifetime_oracle as lo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    nf = lambda r, mean: lo.bayerer(r, mean, m["t_on"], m["i_bond"], m["v_block"], m["d_bond"])  # noqa: E731
    cyc = lo.rainflow_repeating(lo.reversals(inp["series"]))
    r = lo.miner(cyc, nf, inp["duration_s"])
    r["n_f"] = [nf(c["range"], c["mean"]) for c in cyc]
    return r


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
