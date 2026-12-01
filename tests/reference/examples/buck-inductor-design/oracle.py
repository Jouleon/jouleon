#!/usr/bin/env python3
"""Oracle for examples/buck-inductor-design: evaluate_project of examples/projects/buck-inductor-design.jouleon
(simulation mode 1 at the project's base operating point; the mode-4 profile, optimizer
settings or magnetics design inputs of the project do not enter evaluate_project).

Checks that case.json carries the example file unchanged, then computes the expected values
with ../examples_oracle.py (independent reference-case oracles, no Jouleon).

Usage: python3 tests/reference/examples/buck-inductor-design/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import examples_oracle as eo  # noqa: E402
import oracle_util  # noqa: E402

compute = eo.compute

if __name__ == "__main__":
    case = oracle_util.load_case(__file__)
    assert case["input"]["project"] == eo.project_file("buck-inductor-design.jouleon"), "case.json and the example file differ"
    # Closed forms and quadratures at 1e-12..1e-13; fixed points at 1e-10 K: 1e-8 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-8, abs_tol=1e-12)
