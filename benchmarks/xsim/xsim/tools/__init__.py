"""One adapter per simulator. Each adapter translates a `Case`, runs the command-line simulator
and returns the probe samples on the case grid plus timings."""

from __future__ import annotations

import json
import os
import shutil
import signal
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
    step_divisor: int = 10  # GeckoCIRCUITS only: its fixed step is dt_max / k with the smallest usable k >= this


@dataclass
class ToolResult:
    tool: str
    version: str = ""
    samples: dict = field(default_factory=dict)  # probe name -> values on the case grid
    timings: dict = field(default_factory=dict)  # name -> seconds (median of repeats)
    stats: dict = field(default_factory=dict)  # solver statistics (steps, ...)
    error: str | None = None


# Limits applied to every tool command: "mem_bytes" = address-space limit (None = none).
LIMITS: dict = {"mem_bytes": None}


class CommandTimeout(RuntimeError):
    """A tool command exceeded its time limit and was killed together with its child processes."""


def _limit_memory():
    import resource

    resource.setrlimit(resource.RLIMIT_AS, (LIMITS["mem_bytes"], LIMITS["mem_bytes"]))


def run_cmd(cmd, cwd, timeout, env=None):
    """Run a command, capture its output; kills the whole process group after `timeout` s (omc,
    ngspice and the compiled models start child processes)."""
    t0 = time.perf_counter()
    p = subprocess.Popen(
        cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, start_new_session=True,
        preexec_fn=_limit_memory if LIMITS["mem_bytes"] else None,
    )
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise CommandTimeout(f"timeout after {timeout:.0f} s: {' '.join(map(str, cmd))}") from None
    dt = time.perf_counter() - t0
    if p.returncode != 0:
        # Head and tail of stderr: the cause comes first (Julia "ERROR: ..."), a long stack
        # trace after it.
        err_short = err if len(err) <= 6000 else f"{err[:3000]}\n[...]\n{err[-3000:]}"
        raise RuntimeError(f"{' '.join(map(str, cmd))} exited {p.returncode}\n{out[-3000:]}\n{err_short}")
    return subprocess.CompletedProcess(cmd, p.returncode, out, err), dt


def timed_repeat(fn, repeat):
    times, last = [], None
    for _ in range(max(1, repeat)):
        last, dt = fn()
        times.append(dt)
    return last, float(np.median(times)), times


def timed_repeat_json(fn, repeat, key="compute_time_s"):
    """Like `timed_repeat` for a command that prints one JSON object with its own run time under
    `key` (s). Returns (parsed JSON of the last run, median wall time, median of `key` or None)."""
    walls, own, last = [], [], None
    for _ in range(max(1, repeat)):
        out, dt = fn()
        walls.append(dt)
        last = json.loads(out.stdout)
        if isinstance(last.get(key), (int, float)):
            own.append(float(last[key]))
    return last, float(np.median(walls)), (float(np.median(own)) if own else None)


def on_grid(t, y, grid):
    """Linear interpolation onto the case grid. Event points with duplicate times are kept in
    order (np.interp takes the value after the event for t > t_event)."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    return np.interp(grid, t, y)


def which(name):
    return shutil.which(name)
