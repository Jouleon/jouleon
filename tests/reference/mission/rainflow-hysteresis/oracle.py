#!/usr/bin/env python3
"""Oracle for mission/rainflow-hysteresis: the ASTM E1049-85 history with a 4.5 hysteresis
gate. Route: an independent hysteresis filter (lifetime_oracle.hysteresis_reversals; by hand
the reversals are −3, 5, −4, 4, −2) and the ASTM §5.4.4 step list on them: half cycles
8 (mean 1), 9 (0.5), 8 (0), 6 (1).

Usage: python3 tests/reference/mission/rainflow-hysteresis/oracle.py  (exit 0 = case.json agrees)
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import lifetime_oracle as lo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    rev = lo.hysteresis_reversals(inp["series"], inp["hysteresis"])
    assert rev == [-3.0, 5.0, -4.0, 4.0, -2.0], rev
    cycles = lo.rainflow(rev)
    return {"cycles": cycles, "cycles_total": sum(c["count"] for c in cycles), "reversals": len(rev)}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=0.0, abs_tol=1e-15)
