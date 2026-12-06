"""One adapter per simulator. Each adapter translates a `Case`, runs the command-line simulator
and returns the probe samples on the case grid plus timings."""

from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Options:
    rel_tol: float = 1e-6  # relative local error tolerance handed to every solver, in 1
    abs_tol: float = 1e-9  # absolute local error tolerance in V or A
    repeat: int = 3  # timed repetitions; the median is reported
    timeout: float = 1800.0  # per command in s


@dataclass
class ToolResult:
    tool: str
    version: str = ""
    samples: dict = field(default_factory=dict)  # probe name -> values on the case grid
    timings: dict = field(default_factory=dict)  # name -> seconds (median of repeats)
    stats: dict = field(default_factory=dict)  # solver statistics (steps, ...)
    error: str | None = None


def run_cmd(cmd, cwd, timeout, env=None):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    dt = time.perf_counter() - t0
    if p.returncode != 0:
        raise RuntimeError(
            f"{' '.join(map(str, cmd))} exited {p.returncode}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}"
        )
    return p, dt


def timed_repeat(fn, repeat):
    times, last = [], None
    for _ in range(max(1, repeat)):
        last, dt = fn()
        times.append(dt)
    return last, float(np.median(times)), times


def on_grid(t, y, grid):
    """Linear interpolation onto the case grid. Event points with duplicate times are kept in
    order (np.interp takes the value after the event for t > t_event)."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    return np.interp(grid, t, y)


def which(name):
    return shutil.which(name)
