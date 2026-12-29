#!/usr/bin/env python3
"""Time at equal accuracy (work-precision comparison, README, "Time at equal accuracy").

`run.py` gives every tool the same tolerance, but the same tolerance does not mean the same error, so its
times compare different accuracies. This script runs every case with a series of settings per tool,
measures the error and the solver time of each run and reports the fastest setting that reaches a
target error.

    cargo build --release -p jouleon-cli
    python3 benchmarks/xsim/work_precision.py                       # the quick default cases
    python3 benchmarks/xsim/work_precision.py --cases flyback --tools jouleon ngspice geckocircuits

Settings: tools with error control get every relative tolerance of `--rel-tols`, each with the
maximum step `dt_max` of the case and with 10 times that; GeckoCIRCUITS gets a series of fixed steps.

Error: max |y - y_ref| / max |y_ref| over the case grid, worst probe. y_ref is the closed form where the
case has one. A converter case has none; there y_ref is the tool's own run at a much tighter setting, so the
error is that of the solver, not of small differences between the circuit models (edge times,
diode characteristic). The deviation between the tight runs of the tools is listed as a check of these
models.

Writes <out>/work-precision.md and <out>/work-precision.json.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from xsim import cases as case_mod  # noqa: E402
from xsim import compare, references, report  # noqa: E402
from xsim.tools import Options, geckocircuits, jouleon, jouleon_spice, julia_mtk, ngspice, openmodelica  # noqa: E402

TOOLS = {m.NAME: m for m in (jouleon, ngspice, openmodelica, julia_mtk, geckocircuits)}
DEFAULT_CASES = ["rc-step", "rlc-ringdown", "sync-buck", "diode-buck", "igbt-half-bridge", "flyback"]
TARGETS = [1e-2, 1e-3, 1e-4]
REL_TOLS = [1e-2, 1e-3, 1e-4, 1e-5, 1e-6]
# Relative tolerance of the converged run and the divisor of its maximum step.
TIGHT_REL_TOL, TIGHT_STEP_DIVISOR = 1e-8, 10
STEP_FACTORS = [1, 10]  # of the maximum step dt_max of the case
FIXED_STEP_DIVISORS = [1, 2, 5, 10, 20, 40]
TIGHT_FIXED_STEP_DIVISOR = 320


@dataclasses.dataclass
class Point:
    """One run: the setting as text, its error (1) and its solver time (s)."""

    setting: str
    error: float
    time: float


def settings(name: str, rel_tols) -> list:
    """(text, step factor, options) of every run of the tool `name`."""
    if name == geckocircuits.NAME:
        return [(f"dt_max/{k}", 1, {"step_divisor": k}) for k in FIXED_STEP_DIVISORS]
    return [
        (f"rel_tol {r:.0e}" + ("" if f == 1 else f", {f} dt_max"), f, {"rel_tol": r})
        for f in STEP_FACTORS
        for r in rel_tols
    ]


def tight(name: str) -> tuple:
    if name == geckocircuits.NAME:
        return 1, {"step_divisor": TIGHT_FIXED_STEP_DIVISOR}
    return 1 / TIGHT_STEP_DIVISOR, {"rel_tol": TIGHT_REL_TOL}


def fastest(points: list, target: float) -> Point | None:
    """The fastest run with an error of at most `target`, None if no run reaches it."""
    good = [p for p in points if p.error <= target]
    return min(good, key=lambda p: p.time) if good else None


def error(case, samples: dict, ref: dict) -> float:
    """Largest relative error of all probes; NaN (no common points) counts as no result."""
    errors = [compare.max_rel_error(samples[p["name"]], ref[p["name"]]) for p in case.probes]
    return math.inf if any(math.isnan(e) for e in errors) else max(errors)


def run(name: str, case, factor: float, options: dict, args, repeat: int, work: Path):
    """Samples and solver time (s) of one run."""
    mod = jouleon_spice if name == "jouleon" and jouleon_spice.handles(case) else TOOLS[name]
    # The absolute tolerance follows the relative one: 1 mV or 1 mA for signals of 1000 V or A.
    rel_tol = options.get("rel_tol", TIGHT_REL_TOL)
    opts = Options(abs_tol=rel_tol * 1e-3, repeat=repeat, timeout=args.timeout, **options)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    r = mod.run(dataclasses.replace(case, dt_max=case.dt_max * factor), work, opts)
    if r.error:
        raise RuntimeError(r.error)
    return r.samples, r.timings["solve_s"]


def measure(name: str, case, analytic, args, work: Path) -> tuple[list, dict | None]:
    """Work-precision points of one tool and its reference (None if the tight run failed)."""
    ref = analytic
    if ref is None:
        try:
            ref, _ = run(name, case, *tight(name), args, 1, work)
        except Exception as exc:  # noqa: BLE001 - a tool that fails must not stop the others
            print(f"  {name}: no converged run: {str(exc).splitlines()[0][:150]}")
            return [], None
    points = []
    for text, factor, options in settings(name, args.rel_tols):
        try:
            samples, t = run(name, case, factor, options, args, args.repeat, work)
        except Exception as exc:  # noqa: BLE001
            print(f"  {name:13s} {text:26s} failed: {str(exc).splitlines()[0][:120]}")
            continue
        points.append(Point(text, error(case, samples, ref), t))
        print(f"  {name:13s} {text:26s} error {points[-1].error:.1e}  {t * 1e3:9.2f} ms")
    return points, ref


def markdown(env_lines: list, rows: list, targets: list) -> str:
    out = ["# Time at equal accuracy", "", *env_lines, ""]
    for row in rows:
        out += [f"## {row['id']}", "", row["description"], "",
                "| tool | " + " | ".join(f"error ≤ {t:.0e}" for t in targets) + " |",
                "|---" * (len(targets) + 1) + "|"]
        for name, points in row["points"].items():
            cells = []
            for t in targets:
                p = fastest(points, t)
                cells.append("not reached" if p is None else f"{p.time * 1e3:.2f} ms ({p.setting}, error {p.error:.1e})")
            out.append(f"| {name} | " + " | ".join(cells) + " |")
        if row["deviation"]:
            out += ["", "Converged runs against that of Jouleon: "
                    + ", ".join(f"{n} {d:.1e}" for n, d in row["deviation"].items()) + "."]
        out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", nargs="+", default=DEFAULT_CASES)
    ap.add_argument("--tools", nargs="+", help=f"subset of {', '.join(TOOLS)} (default: every installed tool)")
    ap.add_argument("--rel-tols", type=float, nargs="+", default=REL_TOLS)
    ap.add_argument("--targets", type=float, nargs="+", default=TARGETS, help="target errors (1)")
    ap.add_argument("--repeat", type=int, default=3, help="timed repetitions per run, median reported")
    ap.add_argument("--timeout", type=float, default=60.0, help="limit per tool command in s")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()
    wanted = args.tools or [n for n, m in TOOLS.items() if m.available()]
    missing = [n for n in wanted if n not in TOOLS or not TOOLS[n].available()]
    if missing:
        print(f"not installed or unknown: {', '.join(missing)}", file=sys.stderr)
        return 2
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in case_mod.load_all(HERE / "cases", args.cases):
        print(f"\n== {case.id}")
        analytic = references.analytic(case)
        row = {"id": case.id, "description": case.description, "points": {}, "deviation": {}}
        refs = {}
        for name in wanted:
            row["points"][name], refs[name] = measure(
                name, case, analytic, args, args.out / "work-precision" / case.id / name)
        if analytic is None and refs.get("jouleon") is not None:
            row["deviation"] = {n: error(case, r, refs["jouleon"])
                                for n, r in refs.items() if r is not None and n != "jouleon"}
        rows.append(row)
    versions = {n: TOOLS[n].version() for n in wanted}
    env = report.environment(versions, Options(repeat=args.repeat))
    lines = ["Tools: " + ", ".join(f"{n} {v}" for n, v in versions.items()) + ".",
             f"Solver time, median of {args.repeat} runs, without process start (README, \"Metrics\").",
             "Error against the closed form where there is one, else against the converged run of the same tool; the "
             "reference that the text of a case names is that of the main report."]
    (args.out / "work-precision.json").write_text(json.dumps(
        {"environment": env, "targets": args.targets, "cases": [
            {**r, "points": {n: [dataclasses.asdict(p) for p in ps] for n, ps in r["points"].items()}} for r in rows
        ]}, indent=2))
    md = markdown(lines, rows, args.targets)
    (args.out / "work-precision.md").write_text(md)
    print("\n" + md)
    return 0 if all(r["points"].get("jouleon", True) for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
