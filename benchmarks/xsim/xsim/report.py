"""Markdown report and machine-readable results."""

from __future__ import annotations

import math
import os
import platform


def _cpu() -> str:
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "?"


def environment(versions: dict, opts) -> dict:
    return {
        "cpu": _cpu(),
        "cores": os.cpu_count(),
        "os": platform.platform(),
        "python": platform.python_version(),
        "versions": versions,
        "rel_tol": opts.rel_tol,
        "abs_tol": opts.abs_tol,
        "repeat": opts.repeat,
    }


def _e(x) -> str:
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1e}"


def _t(x) -> str:
    if x is None:
        return "–"
    if x < 1e-3:
        return f"{x * 1e6:.0f} µs"
    if x < 1.0:
        return f"{x * 1e3:.1f} ms"
    return f"{x:.2f} s"


def markdown(env: dict, rows: list, tools: list) -> str:
    out = ["# Jouleon cross-simulator comparison", ""]
    out.append(f"- CPU: {env['cpu']} ({env['cores']} threads), {env['os']}")
    out.append("- Versions: " + ", ".join(f"{k} {v}" for k, v in env["versions"].items()))
    out.append(f"- Solver settings for every tool: rel_tol = {env['rel_tol']}, abs_tol = {env['abs_tol']}, "
               f"max step = case dt_max; timings are the median of {env['repeat']} runs")
    out.append("")
    out.append("## Accuracy")
    out.append("")
    out.append("Max error over the case grid relative to the largest reference value. Reference: closed form "
               "(analytic) or the point-wise median of the other tools (consensus). ✗ = above the case tolerance.")
    out.append("")
    out.append("| Case | Probe | Reference | Tolerance | " + " | ".join(tools) + " |")
    out.append("|---|---|---|---|" + "---|" * len(tools))
    for r in rows:
        for probe in r["probes"]:
            cells = []
            for t in tools:
                tr = r["tools"].get(t)
                if tr is None:
                    cells.append("not run")
                elif tr.get("error"):
                    cells.append("error")
                else:
                    e = tr["errors"].get(probe)
                    mark = "" if e is None or math.isnan(e) else (" ✓" if e <= r["tolerance"] else " ✗")
                    cells.append(_e(e) + mark)
            out.append(f"| {r['id']} | {probe} | {r['reference']} | {r['tolerance']:.0e} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("## Run time")
    out.append("")
    out.append("Wall time of the whole command-line run (process start, parsing, solve, output). In brackets: "
               "the solve time the tool reports itself (ngspice: transient analysis time; OpenModelica: "
               "`simulation` of the compiled executable, with the translate + C compile time listed as build; "
               "Julia: warm `solve` in a running session, with the first solve including JIT compilation).")
    out.append("")
    out.append("| Case | Elements | " + " | ".join(tools) + " |")
    out.append("|---|---|" + "---|" * len(tools))
    for r in rows:
        cells = []
        for t in tools:
            tr = r["tools"].get(t)
            if tr is None or tr.get("error"):
                cells.append("–")
                continue
            tm = tr["timings"]
            s = _t(tm.get("total_wall_s"))
            if t == "openmodelica":
                s = f"build {_t(tm.get('build_s'))} + run {_t(tm.get('run_wall_s'))} ({_t(tm.get('solve_s'))})"
            elif t == "julia-mtk":
                s = f"{s} (first {_t(tm.get('first_solve_s'))}, warm {_t(tm.get('solve_s'))})"
            elif "solve_s" in tm and t != "jouleon":
                s = f"{s} ({_t(tm['solve_s'])})"
            cells.append(s)
        out.append(f"| {r['id']} | {r['size']} | " + " | ".join(cells) + " |")
    errs = [(r["id"], t, tr["error"]) for r in rows for t, tr in r["tools"].items() if tr.get("error")]
    if errs:
        out.append("")
        out.append("## Errors")
        out.append("")
        for cid, t, e in errs:
            out.append(f"- **{cid} / {t}**: `{e.splitlines()[0][:300] if e else ''}`")
    out.append("")
    return "\n".join(out)
