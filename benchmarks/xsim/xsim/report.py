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


# What the two run times of each tool cover (same text in the Markdown and the HTML report).
# total = `total_wall_s`, solver = `solve_s`; both are medians over the repeated runs.
TIME_SCOPE = {
    "jouleon": (
        "Wall time of the `jouleon` CLI process: process start, reading and parsing the JSON input, "
        "the solve, writing the JSON result to stdout.",
        "`compute_time_s` that the CLI measures itself (`--timing`) around the tool call: input "
        "conversion to the netlist, the transient solve, building the result (sampled probes, "
        "statistics). No process start, file I/O or printing. Transformer cases go through the SPICE "
        "import; there the time also includes turning the schematic into nets.",
    ),
    "ngspice": (
        "Wall time of `ngspice -b deck.cir`: process start, reading the deck, the transient analysis, "
        "writing the `wrdata` result file.",
        "\"Transient analysis time\" that ngspice reports itself (`rusage trantime`): the transient "
        "analysis only (time-step loop with matrix load and solve), in steps of 1 ms.",
    ),
    "openmodelica": (
        "Build + run: `omc` translating the model and compiling the C code (build, shown separately), "
        "plus the wall time of the compiled executable (start, initialisation, integration, writing "
        "the CSV result).",
        "\"simulation\" time that the executable reports itself (`-lv=LOG_STATS`): the integration "
        "with DASSL only, without initialisation and result output.",
    ),
    "julia-mtk": (
        "Wall time of the `julia` process: start, loading the packages, building and simplifying the "
        "ModelingToolkit system, creating the ODE problem, the first solve including JIT compilation, "
        "the warm repeat solves and writing the CSV.",
        "Warm `solve` measured in the running Julia session with `@elapsed` (median of the repeats), "
        "compiled code only. The first solve including JIT compilation is shown in brackets.",
    ),
    "geckocircuits": (
        "Wall time of the `java` process: start of the Java machine and of the program (without showing "
        "its window), opening the circuit file, building the netlist, the first simulation, writing the "
        "recorded signals.",
        "The time-step loop alone, measured by the batch driver around `simulateSteps`: median of warm "
        "repeats in one process, without start-up and result output. The first simulation of a process, "
        "with the Java machine still compiling, is shown in brackets. Fixed step: at least ten "
        "steps per dt_max, in every case.",
    ),
}


def total_cell(t: str, tm: dict) -> str:
    """Total run time of tool `t` for one case, with its parts where the tool splits them."""
    s = _t(tm.get("total_wall_s"))
    if t == "openmodelica" and "build_s" in tm:
        s = f"{s} (build {_t(tm.get('build_s'))} + run {_t(tm.get('run_wall_s'))})"
    return s


def solver_cell(t: str, tm: dict) -> str:
    """Solver time of tool `t` for one case (– if the tool reported none)."""
    s = _t(tm.get("solve_s"))
    if t in ("julia-mtk", "geckocircuits") and "first_solve_s" in tm:
        s = f"{s} (first {_t(tm.get('first_solve_s'))})"
    return s


# Legend of the mark in the run time tables.
FASTEST_NOTE = ("{mark} = fastest tool of the case among those within the case tolerance. More than one is marked "
                "where the times cannot be told apart (ngspice reports its solver time in steps of 1 ms).")

# Resolution of a solver time in s, for tools that report it in coarse steps.
SOLVE_RESOLUTION_S = {"ngspice": 1e-3}


def fastest(row: dict, tools: list, key: str) -> list:
    """The tools with the shortest time `key` ("solve_s" or "total_wall_s") in one case.

    Only a tool that ran without an error and met the case tolerance on every probe counts, and at
    least two such tools are needed (else an empty list). More than one tool comes back where the
    resolution of a reported time does not tell them apart."""
    spans = {}
    for t in tools:
        tr = row["tools"].get(t)
        if tr is None or tr.get("error"):
            continue
        # No error value (None, NaN) means no reference to compare with, not a miss.
        if any(e is not None and e > row["tolerance"] for e in tr.get("errors", {}).values()):
            continue
        v = tr["timings"].get(key)
        if v is None or not math.isfinite(v):
            continue
        half = SOLVE_RESOLUTION_S.get(t, 0.0) / 2 if key == "solve_s" else 0.0
        spans[t] = (v - half, v + half)
    if len(spans) < 2:
        return []
    best = min(hi for _, hi in spans.values())
    return [t for t, (lo, _) in spans.items() if lo <= best]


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
    if "geckocircuits" in tools:
        out.append("- Exception: geckocircuits has a fixed time step and no error control. It runs with "
                   "dt_max/10 (shorter where a gate edge would miss the step grid) and is compared with the "
                   "consensus of the other tools without being part of it")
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
    out.append("## Expected vs. simulated values")
    out.append("")
    out.append("What each case computes and what it is checked against. Expected = closed form (analytic) "
               "or the point-wise median of all tools (consensus); allowed = tolerance × largest expected "
               "value of the probe. Check points: 25 %, 50 % and 100 % of t_stop and the point of the "
               "largest Jouleon deviation. Every grid point is compared, the full curves are in "
               "`<case>.csv`.")
    checks = [(r["id"], c) for r in rows for c in r.get("checks", [])]
    if checks:
        out.append("")
        out.append("Explicit expected values written in the case files (closed forms, derivation in `source`):")
        out.append("")
        out.append("| Case | Check | Expected | Allowed ± | " + " | ".join(tools) + " |")
        out.append("|---|---|---|---|" + "---|" * len(tools))
        for cid, c in checks:
            cells = []
            for t in tools:
                v = c["values"].get(t)
                if v is None or not math.isfinite(v):
                    cells.append("–")
                else:
                    cells.append(f"{v:.6g}{' ✓' if abs(v - c['expected']) <= c['tol_abs'] else ' ✗'}")
            out.append(f"| {cid} | {c['name']} | {c['expected']:.6g} | {c['tol_abs']:.2g} | " + " | ".join(cells) + " |")
        for cid, c in checks:
            out.append(f"\n- *{cid} – {c['name']}:* {c['source']}")
    for r in rows:
        out.append("")
        out.append(f"### {r['id']}")
        out.append("")
        out.append(f"Input: {r['description']} Netlist: `benchmarks/xsim/cases/` ({r['size']} elements).")
        out.append("")
        unit = {"v": "V", "t": "°C", "i": "A"}
        out.append("| Probe | t | Expected | Allowed ± | " + " | ".join(tools) + " |")
        out.append("|---|---|---|---|" + "---|" * len(tools))
        for c in r.get("checkpoints", []):
            u = unit.get(c["probe"][0], "")
            cells = []
            for t in tools:
                v = c["values"].get(t)
                if v is None:
                    cells.append("–")
                else:
                    ok = abs(v - c["reference"]) <= c["allowed_abs"]
                    cells.append(f"{v:.6g}{' ✓' if ok else ' ✗'}")
            out.append(f"| {c['probe']} | {_t(c['t_s']).replace(' s', ' s')} | {c['reference']:.6g} {u} | "
                       f"{c['allowed_abs']:.2g} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("## Run time")
    out.append("")
    out.append("Two times per tool and case, both the median of the repeated runs. *Total time* is what a "
               "user waits for on the command line; *solver time* is the numerical work alone as the tool "
               "measures it itself. Compare solver times between tools for the kernels, total times for "
               "the user's view (process start, compilation and file output included).")
    out.append("")
    out.append(FASTEST_NOTE.format(mark="★ and bold"))
    out.append("")
    out.append("| Tool | Total time covers | Solver time covers |")
    out.append("|---|---|---|")
    for t in tools:
        total, solver = TIME_SCOPE.get(t, ("wall time of the command-line run", "time reported by the tool"))
        out.append(f"| {t} | {total} | {solver} |")
    for title, cell, key in (("Solver time", solver_cell, "solve_s"), ("Total time", total_cell, "total_wall_s")):
        out.append("")
        out.append(f"### {title}")
        out.append("")
        out.append("| Case | Elements | " + " | ".join(tools) + " |")
        out.append("|---|---|" + "---|" * len(tools))
        for r in rows:
            cells = []
            best = fastest(r, tools, key)
            for t in tools:
                tr = r["tools"].get(t)
                text = "–" if tr is None or tr.get("error") else cell(t, tr["timings"])
                cells.append(f"★ **{text}**" if t in best else text)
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
