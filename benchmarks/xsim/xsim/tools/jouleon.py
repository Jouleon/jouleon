"""Adapter for the Jouleon kernel through the CLI (`jouleon transient`, tool transient_simulate).

The CLI only parses JSON and calls jouleon-core, so its wall time is the kernel time plus a few
milliseconds of process start.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import Options, ToolResult, run_cmd, timed_repeat

NAME = "jouleon"


def binary() -> str | None:
    env = os.environ.get("JOULEON_BIN")
    if env:
        return env
    root = Path(__file__).resolve().parents[4]
    p = root / "target" / "release" / "jouleon"
    return str(p) if p.exists() else None


def available():
    return binary() is not None


def version() -> str:
    p, _ = run_cmd([binary(), "--version"], None, 60)
    return p.stdout.strip().removeprefix("jouleon").strip()


def tool_input(case, opts: Options) -> dict:
    return {
        "circuit": case.circuit,
        "initial_state": case.initial_state,
        "t_stop": case.t_stop,
        "dt_max": case.dt_max,
        "rel_tol": opts.rel_tol,
        "abs_tol": opts.abs_tol,
        "probes": case.probes,
        # The case grid is uniform (np.linspace): forward it as a grid, not as a long list.
        "sample_grid": {"t_start": float(case.grid[0]), "t_stop": float(case.grid[-1]), "n": len(case.grid)},
    }


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    inp = workdir / "input.json"
    inp.write_text(json.dumps(tool_input(case, opts)))
    out, wall, _ = timed_repeat(
        lambda: run_cmd([binary(), "transient", str(inp), "--compact"], workdir, opts.timeout), opts.repeat
    )
    (workdir / "output.json").write_text(out.stdout)
    r = json.loads(out.stdout)
    for p in case.probes:
        res.samples[p["name"]] = r["samples"][p["name"]]
    res.timings["total_wall_s"] = wall
    res.timings["solve_s"] = wall
    for k in ("steps_accepted", "steps_rejected", "points"):
        if k in r:
            res.stats[k] = r[k]
    # Linear-solver counters (jouleon-core, K3): factorizations, linear_solves, matrix_dim, nnz_lu.
    res.stats.update(r.get("solver_stats", {}))
    return res
