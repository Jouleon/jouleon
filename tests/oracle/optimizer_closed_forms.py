#!/usr/bin/env python3
"""Closed forms used by the optimizer verification (issue #193), checked numerically.

1. f(x) = a·x + b/x on x > 0: f'(x) = a − b/x² = 0 → x* = √(b/a), f(x*) = 2·√(a·b)
   (acceptance 1; used by crates/jouleon-core/src/optimize/tests.rs, reviewed in V20-VER-01).
   Check: scipy minimize_scalar (bounded, xatol 1e-12) on the parameter sets of that test.
2. P(n) = I²·R/n + n·P_sw over integer n ≥ 1: the continuous optimum n_c = I·√(R/P_sw) and the
   integer optimum is ⌊n_c⌋ or ⌈n_c⌉, whichever has the lower P (acceptance 4; the project model
   has no parallel-device count, so no reference case runs it through a tool). Check: brute
   force over n = 1 … 200 for a few (I, R, P_sw).

No Jouleon. Exit code 0 when every check holds.
"""

import math
import sys

from scipy import optimize


def main() -> int:
    ok = True
    for a, b, lo, hi in [(2.0, 8.0, 0.1, 10.0), (1.0, 3.0, 0.01, 100.0), (5e-3, 7.0, 1.0, 1e3), (3.7, 0.11, 1e-3, 2.0)]:
        x_star = math.sqrt(b / a)
        r = optimize.minimize_scalar(lambda x: a * x + b / x, bounds=(lo, hi), method="bounded",
                                     options={"xatol": 1e-12 * x_star})
        dev = abs(r.x / x_star - 1)
        f_dev = abs((a * x_star + b / x_star) / (2 * math.sqrt(a * b)) - 1)
        good = dev < 1e-7 and f_dev < 1e-15
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} a·x + b/x, a={a} b={b}: x* = {x_star:.12g}, numerical {r.x:.12g} ({dev:.1e})")
    for i, r_on, p_sw in [(100.0, 4e-3, 2.0), (60.0, 10e-3, 1.5), (30.0, 25e-3, 0.4)]:
        n_c = i * math.sqrt(r_on / p_sw)
        p = lambda n: i * i * r_on / n + n * p_sw
        n_int = min((math.floor(n_c), math.ceil(n_c)), key=lambda n: (p(n), n)) if n_c >= 1 else 1
        brute = min(range(1, 201), key=lambda n: (p(n), n))
        good = n_int == brute
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} n·P_sw + I²R/n, I={i} R={r_on} P_sw={p_sw}: n_c = {n_c:.6g}, n* = {n_int}, brute force {brute}")
    print("passed" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
