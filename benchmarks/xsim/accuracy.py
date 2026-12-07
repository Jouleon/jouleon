#!/usr/bin/env python3
"""Global accuracy of the Jouleon kernel against the closed forms (README, "Accuracy at tight
tolerances").

For every analytic case (`rc-step`, `rlc-ringdown`, `cauer-thermal`) and rel_tol = 1e-3 … 1e-8
the case runs once with a `dt_max` that never limits the step (`dt_max` = t_stop) and the error
max|y − y_ref| / max|y_ref| of every probe is measured twice: at the accepted step points
(integration error alone) and on the case grid (what the report sees: integration plus output
interpolation). The converter cases run with their own `dt_max` and are listed with their step
counts and wall times, the cost side of the comparison.

    cargo build --release -p jouleon-cli
    python3 benchmarks/xsim/accuracy.py [--rel-tols 1e-4 1e-6 1e-8] [--markdown]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from xsim import cases as cases_mod  # noqa: E402
from xsim import references  # noqa: E402
from xsim.compare import max_rel_error  # noqa: E402
from xsim.tools import Options, jouleon, jouleon_spice  # noqa: E402

ACCURACY = ["rc-step", "rlc-ringdown", "cauer-thermal"]
CONVERTERS = ["sync-buck", "diode-buck", "flyback", "igbt-half-bridge", "transformer-4w", "rc-ladder-1000"]


def run(case, rel_tol: float, dt_max: float, abs_tol: float, every_point: bool) -> tuple[dict, float]:
    inp = {
        "circuit": case.circuit,
        "initial_state": case.initial_state,
        "t_stop": case.t_stop,
        "dt_max": dt_max,
        "rel_tol": rel_tol,
        "abs_tol": abs_tol,
        "probes": case.probes,
        "sample_grid": {"t_start": float(case.grid[0]), "t_stop": float(case.grid[-1]), "n": len(case.grid)},
    }
    if every_point:
        # Every accepted point up to the output limit (beyond it a min/max subset of them).
        inp["max_points"] = 100_000
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "input.json"
        p.write_text(json.dumps(inp))
        t0 = time.perf_counter()
        out = subprocess.run([jouleon.binary(), "transient", str(p), "--compact"], capture_output=True, text=True, check=True)
        wall = time.perf_counter() - t0
    return json.loads(out.stdout), wall


def accuracy_rows(case, rel_tols, abs_tol):
    model = references.MODELS[case.reference["model"]]
    params = case.reference["params"]
    ref_grid = model(case.grid, **params)
    rows = []
    for rt in rel_tols:
        r, _ = run(case, rt, case.t_stop, abs_tol, True)
        e_steps, e_grid = 0.0, 0.0
        for p in case.probes:
            n = p["name"]
            w = r["waveforms"][n]
            t = np.asarray(w["t_s"])
            ref_steps = model(t, **params)[n]
            # Same scale as on the grid (max |y_ref| of the case).
            scale = np.max(np.abs(ref_grid[n]))
            e_steps = max(e_steps, float(np.max(np.abs(np.asarray(w["values"]) - ref_steps)) / scale))
            e_grid = max(e_grid, max_rel_error(r["samples"][n], ref_grid[n]))
        rows.append((rt, r["steps_accepted"], r["steps_rejected"], e_steps, e_grid, max(e_steps, e_grid) / rt))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rel-tols", type=float, nargs="+", default=[1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8])
    ap.add_argument("--abs-tol", type=float, default=1e-9)
    ap.add_argument("--converter-rel-tol", type=float, default=1e-6)
    ap.add_argument("--repeat", type=int, default=3, help="wall-time repeats of the converter cases (median is shown)")
    ap.add_argument("--skip-converters", action="store_true")
    args = ap.parse_args()
    if jouleon.binary() is None:
        print("build the CLI first: cargo build --release -p jouleon-cli", file=sys.stderr)
        return 2
    all_cases = {c.id: c for c in cases_mod.load_all(HERE / "cases")}
    worst = 0.0
    for cid in ACCURACY:
        case = all_cases[cid]
        print(f"\n`{cid}` (dt_max = t_stop = {case.t_stop:g} s)\n")
        print("| rel_tol | steps | rejected | error at steps | error on grid | error / rel_tol |")
        print("|---|---|---|---|---|---|")
        for rt, acc, rej, es, eg, ratio in accuracy_rows(case, args.rel_tols, args.abs_tol):
            worst = max(worst, ratio)
            print(f"| {rt:.0e} | {acc} | {rej} | {es:.2e} | {eg:.2e} | {ratio:.2f} |")
    print(f"\nworst error / rel_tol: {worst:.2f}")
    if not args.skip_converters:
        print(f"\nConverter and ladder cases (case dt_max, rel_tol {args.converter_rel_tol:g}):\n")
        print("| case | steps | rejected | factorizations | wall (s, median) |")
        print("|---|---|---|---|---|")
        for cid in CONVERTERS:
            case = all_cases.get(cid)
            if case is None:
                continue
            mod = jouleon_spice if jouleon_spice.handles(case) else jouleon
            with tempfile.TemporaryDirectory() as d:
                r = mod.run(case, Path(d), Options(rel_tol=args.converter_rel_tol, abs_tol=args.abs_tol, repeat=args.repeat))
            s = r.stats
            print(
                f"| {cid} | {s.get('steps_accepted', '')} | {s.get('steps_rejected', '')} | "
                f"{s.get('factorizations', '')} | {r.timings['total_wall_s']:.3f} |"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
