#!/usr/bin/env python3
"""Run the cross-simulator comparison: Jouleon kernel vs. ngspice, OpenModelica,
Julia/ModelingToolkit and GeckoCIRCUITS, all run from the command line on Linux.

    python3 benchmarks/xsim/run.py                       # every case, every installed tool
    python3 benchmarks/xsim/run.py --cases rc-step sync-buck --tools jouleon ngspice
    python3 benchmarks/xsim/run.py --repeat 5 --out /tmp/xsim

Writes <out>/report.md, <out>/results.json and <out>/<case>.csv (grid, reference, every tool) and
keeps every generated input (deck, model, script) under <out>/work/. Exit code 1 if the Jouleon
kernel fails, misses a case tolerance or (with --baseline) is more than 1.5x slower than the baseline
(other tools only produce warnings), 2 if a requested tool
is not installed.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import shutil
import sys
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from xsim import baseline as baseline_mod  # noqa: E402
from xsim import cases as case_mod  # noqa: E402
from xsim import compare, references, report, report_html  # noqa: E402
from xsim import tools as tools_pkg  # noqa: E402
from xsim.tools import Options, ToolResult, geckocircuits, jouleon, jouleon_spice, julia_mtk, ngspice, openmodelica  # noqa: E402

TOOLS = {m.NAME: m for m in (jouleon, ngspice, openmodelica, julia_mtk, geckocircuits)}


def checkpoints(case, results, analytic) -> list:
    pts = []
    n = len(case.grid)
    for p in case.probes:
        name = p["name"]
        ref = np.asarray(analytic[name]) if analytic is not None else compare.consensus(results, name, exclude=None)
        if ref is None:
            continue
        idx = [round(0.25 * (n - 1)), round(0.5 * (n - 1)), n - 1]
        jr = results.get("jouleon")
        if jr is not None and jr.error is None:
            dev = np.abs(np.asarray(jr.samples[name], dtype=float) - ref)
            if np.isfinite(dev).any():
                idx.append(int(np.nanargmax(dev)))
        scale = float(np.nanmax(np.abs(ref))) if np.isfinite(ref).any() else 0.0
        for k in sorted(set(idx)):
            vals = {}
            for tool, r in results.items():
                if r.error is None:
                    v = float(r.samples[name][k])
                    vals[tool] = None if not math.isfinite(v) else v
            pts.append({
                "probe": name,
                "t_s": float(case.grid[k]),
                "reference": float(ref[k]),
                "allowed_abs": case.tolerance * scale,
                "values": vals,
            })
    return pts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", nargs="*", help="case ids (a family id such as rc-ladder selects all sizes)")
    ap.add_argument("--tools", nargs="*", help=f"subset of {', '.join(TOOLS)} (default: every installed tool)")
    ap.add_argument("--repeat", type=int, default=3, help="timed repetitions per run, median reported")
    ap.add_argument("--rel-tol", type=float, default=1e-6, help="relative tolerance for every solver")
    ap.add_argument("--abs-tol", type=float, default=1e-9, help="absolute tolerance for every solver (V or A)")
    ap.add_argument("--timeout", type=float, default=1800.0, help="limit per tool command in s")
    ap.add_argument("--heavy", action="store_true",
                    help="also run the heavy cases (rc-ladder-10000); they run when named in --cases anyway")
    ap.add_argument("--heavy-timeout", type=float, default=900.0,
                    help="limit per tool command in s for heavy cases; a tool that exceeds it is reported "
                         "as a timeout; any Jouleon failure of a heavy case is a warning, not a gate failure")
    ap.add_argument("--mem-limit-gb", type=float, default=None,
                    help="address-space limit per tool command in GB (a tool that exceeds it fails, the run goes on)")
    ap.add_argument("--baseline", type=Path, default=None,
                    help="results.json of an earlier run on the same machine: Jouleon wall times more than "
                         "--baseline-factor above it are a gate failure (see xsim/baseline.py for the noise rules)")
    ap.add_argument("--baseline-factor", type=float, default=baseline_mod.DEFAULT_FACTOR,
                    help="regression threshold on the wall-time ratio (default 1.5)")
    ap.add_argument("--baseline-floor-ms", type=float, default=baseline_mod.DEFAULT_FLOOR_S * 1e3,
                    help="cases where both times are below this are not judged (timer noise, default 20 ms)")
    ap.add_argument("--baseline-slack-ms", type=float, default=baseline_mod.DEFAULT_MIN_DELTA_S * 1e3,
                    help="a regression must also exceed the baseline by this absolute amount (default 10 ms)")
    ap.add_argument("--tool-max-elements", nargs="*", default=[], metavar="TOOL=N",
                    help="skip cases with more than N elements for TOOL (e.g. julia-mtk=300: the MTK model "
                         "build of rc-ladder-1000 needs more memory than a 7 GB runner has)")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()

    base_data = None
    if args.baseline is not None:
        try:
            base_data = baseline_mod.load(args.baseline)
        except (OSError, ValueError) as exc:
            print(f"cannot read baseline: {exc}", file=sys.stderr)
            return 2
    opts = Options(rel_tol=args.rel_tol, abs_tol=args.abs_tol, repeat=args.repeat, timeout=args.timeout)
    wanted = args.tools or [n for n, m in TOOLS.items() if m.available()]
    missing = [n for n in wanted if n not in TOOLS or not TOOLS[n].available()]
    if missing:
        print(f"not installed or unknown: {', '.join(missing)} (see benchmarks/xsim/setup-linux.sh)", file=sys.stderr)
        return 2
    if "jouleon" not in wanted:
        print("warning: jouleon not selected, nothing is judged", file=sys.stderr)
    print("tools:", ", ".join(wanted))

    if args.mem_limit_gb:
        tools_pkg.LIMITS["mem_bytes"] = int(args.mem_limit_gb * 2**30)
    cases = case_mod.load_all(HERE / "cases", args.cases, include_heavy=args.heavy)
    if not cases:
        print("no case selected", file=sys.stderr)
        return 2
    # Adapters run tools with the case work directory as cwd, so every path must be absolute.
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    work = args.out / "work"
    if work.exists():
        shutil.rmtree(work)

    max_elements = {}
    for item in args.tool_max_elements:
        tool, _, n = item.partition("=")
        max_elements[tool] = int(n)

    versions = {}
    rows, failed = [], []
    curves = {}
    for case in cases:
        print(f"\n== {case.id} ({case.size} elements{', heavy' if case.heavy else ''})")
        results: dict[str, ToolResult] = {}
        case_opts = dataclasses.replace(opts, timeout=args.heavy_timeout, repeat=1) if case.heavy else opts
        for name in wanted:
            if name in max_elements and case.size > max_elements[name]:
                print(f"  {name:13s} skipped ({case.size} elements > --tool-max-elements {max_elements[name]})")
                continue
            wd = work / case.id / name
            wd.mkdir(parents=True, exist_ok=True)
            mod = TOOLS[name]
            if name == "jouleon" and jouleon_spice.handles(case):
                mod = jouleon_spice  # elements the transient_simulate schema does not take (transformer)
            try:
                r = mod.run(case, wd, case_opts)
                versions.setdefault(name, r.version)
            except Exception as exc:  # noqa: BLE001 - a broken tool must not stop the others
                r = ToolResult(name, error=f"{exc}")
                (wd / "error.txt").write_text(traceback.format_exc())
            results[name] = r
            t = r.timings.get("total_wall_s")
            print(f"  {name:13s} {'ERROR ' + r.error.splitlines()[0][:120] if r.error else f'{t:.3f} s'}")
            if r.error:
                lines = [ln for ln in r.error.splitlines()[1:] if ln.strip()]
                # The cause (Julia "ERROR: ...", Python "...Error: ...") and the last lines: the
                # log of a GitHub run is often all there is (artifacts may not be reachable).
                cause = next((k for k, ln in enumerate(lines) if "ERROR" in ln or "Error:" in ln), None)
                head = lines[cause : cause + 4] if cause is not None else []
                tail = [ln for ln in lines[-3:] if ln not in head]
                for ln in head + tail:
                    print(f"  {'':13s}   {ln[:200]}")
        analytic = references.analytic(case)
        errors = compare.evaluate(case, results, analytic)
        row = {
            "id": case.id,
            "description": case.description,
            "purpose": case.purpose,
            "size": case.size,
            "reference": "analytic" if analytic is not None else "consensus",
            "tolerance": case.tolerance,
            "probes": [p["name"] for p in case.probes],
            "tools": {},
        }
        for name, r in results.items():
            row["tools"][name] = {
                "version": r.version,
                "error": r.error,
                "errors": errors.get(name, {}),
                "timings": r.timings,
                "stats": r.stats,
            }
            for probe, e in errors.get(name, {}).items():
                print(f"  {name:13s} {probe:8s} max rel error {e:.2e}")
        # Expected vs. simulated values at a few check points, so the report shows what was
        # compared and not only the error: t = 25 %, 50 %, 100 % of t_stop and, per probe, the
        # grid point where the Jouleon error is largest.
        row["checkpoints"] = checkpoints(case, results, analytic)
        curves[case.id] = report_html.curves_for(case, results, analytic, compare.consensus)
        # Explicit expected values from the case file (closed forms written next to the case).
        row["checks"] = []
        for chk in case.checks:
            if chk["expected"] == "reference":
                if analytic is None:
                    raise ValueError(f"{case.id}: check '{chk['name']}' wants the analytic reference, the case has none")
                chk = {**chk, "expected": compare.measure(case, analytic, chk)}
            got = {t: compare.measure(case, r.samples, chk) for t, r in results.items() if r.error is None}
            row["checks"].append({**chk, "values": got})
            v = got.get("jouleon")
            if v is not None:
                ok = math.isfinite(v) and abs(v - chk["expected"]) <= chk["tol_abs"]
                print(f"  check {chk['name']}: expected {chk['expected']:.6g}, jouleon {v:.6g} {'ok' if ok else 'FAIL'}")
                if not ok:
                    failed.append(f"{case.id}: check '{chk['name']}' jouleon {v:.6g} != {chk['expected']:.6g} ± {chk['tol_abs']}")
        rows.append(row)
        # Per-case CSV with the reference and every tool on the grid.
        cols, head = [case.grid], ["t_s"]
        for p in case.probes:
            n = p["name"]
            if analytic is not None:
                cols.append(np.asarray(analytic[n]))
                head.append(f"{n}_reference")
            for name, r in results.items():
                if r.error is None:
                    cols.append(np.asarray(r.samples[n], dtype=float))
                    head.append(f"{n}_{name}")
        np.savetxt(args.out / f"{case.id}.csv", np.column_stack(cols), delimiter=",", header=",".join(head), comments="")
        # Gate: the Jouleon kernel must run and stay inside the tolerance.
        jr = row["tools"].get("jouleon")
        if jr is not None:
            if jr["error"] and case.heavy:
                # Heavy cases track what the kernel cannot do yet (time, memory, input limits):
                # reported, not a gate failure; an accuracy miss of a finished run still is one.
                print(f"  warning: jouleon did not finish {case.id}: {jr['error'].splitlines()[-1][:150]} (not a gate failure)")
            elif jr["error"]:
                failed.append(f"{case.id}: jouleon error")
            for probe, e in jr["errors"].items():
                if not math.isnan(e) and e > case.tolerance:
                    failed.append(f"{case.id}/{probe}: jouleon error {e:.2e} > {case.tolerance:.0e}")

    env = report.environment(versions, opts)
    (args.out / "results.json").write_text(json.dumps({"environment": env, "cases": rows}, indent=2))
    md = report.markdown(env, rows, wanted)
    if base_data is not None:
        entries = baseline_mod.compare(base_data, rows, args.baseline_factor,
                                       args.baseline_floor_ms / 1e3, args.baseline_slack_ms / 1e3)
        tbl = baseline_mod.table(entries, args.baseline_factor)
        print("\n" + tbl)
        md += f"\n## Performance vs. baseline (`{args.baseline.name}`)\n\n{tbl}\n"
        failed += [f"performance regression {m}" for m in baseline_mod.failures(entries, args.baseline_factor)]
    (args.out / "report.md").write_text(md)
    (args.out / "report.html").write_text(report_html.build(env, rows, wanted, curves))
    print(f"\nreport: {args.out / 'report.md'}, {args.out / 'report.html'} (interactive charts)")
    if failed:
        print("FAILED:\n  " + "\n  ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
