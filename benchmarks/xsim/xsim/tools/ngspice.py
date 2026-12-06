"""Adapter for ngspice in batch mode (`ngspice -b deck.cir`).

Translation of the Jouleon netlist:
- R, C (IC = v0), L (IC = i0), V/I sources (DC, step and pulse as PULSE, sine as SIN) map 1:1;
  `.tran ... uic` starts from the element initial conditions like `initial_state: element_ic`.
- A PWM switch becomes a voltage-controlled switch `S` (model SW, ron/roff, vt = 0.5 V, no
  hysteresis) driven by its own PULSE gate source with EDGE_S rise and fall times.
- Every current probe gets a 0 V sense source in series (same sign as the Jouleon element current
  n_plus -> n_minus).
ngspice does not store the t = 0 point under `uic`, so grid points before its first time point are
left out of the comparison (NaN).
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

from . import Options, ToolResult, run_cmd, timed_repeat, which

NAME = "ngspice"
EDGE_S = 1e-10  # rise / fall time of pulse and gate sources in s (ngspice needs tr, tf > 0)
BIG_S = 1e30  # "never" in s


def available():
    return which("ngspice") is not None


def version() -> str:
    p, _ = run_cmd(["ngspice", "-v"], None, 60)
    m = re.search(r"ngspice-(\S+)", p.stdout)
    return m.group(1) if m else "?"


def _src(w: dict | None, dc: float | None) -> str:
    if w is None or w["kind"] == "dc":
        return f"DC {dc if w is None else w['value']!r}"
    k = w["kind"]
    if k == "step":
        return f"PULSE({w['v0']!r} {w['v1']!r} {w['t0']!r} {EDGE_S} {EDGE_S} {BIG_S} {BIG_S})"
    if k == "pulse":
        return (
            f"PULSE({w['v_low']!r} {w['v_high']!r} {w.get('delay', 0.0)!r} {EDGE_S} {EDGE_S} "
            f"{max(w['width'] - EDGE_S, 0.0)!r} {w['period']!r})"
        )
    if k == "sine":
        phase_deg = math.degrees(w.get("phase", 0.0))
        return f"SIN({w.get('offset', 0.0)!r} {w['amplitude']!r} {w['f']!r} 0 0 {phase_deg!r})"
    raise ValueError(k)


def deck(case, opts: Options, data_file: str) -> str:
    sensed = {p["element"] for p in case.probes if p["kind"] == "current"}
    lines = [f"* jouleon xsim case {case.id}"]
    models = []
    for e in case.elements():
        name = e["name"]
        a, b = e["nodes"]
        if name in sensed:
            mid = f"xs_{name}"
            lines.append(f"VS_{name} {mid} {b} DC 0")
            b = mid
        k = e["kind"]
        if k == "resistor":
            lines.append(f"R_{name} {a} {b} {e['r']!r}")
        elif k == "capacitor":
            lines.append(f"C_{name} {a} {b} {e['c']!r} IC={e.get('v0', 0.0)!r}")
        elif k == "inductor":
            lines.append(f"L_{name} {a} {b} {e['l']!r} IC={e.get('i0', 0.0)!r}")
        elif k == "voltage_source":
            lines.append(f"V_{name} {a} {b} {_src(e.get('waveform'), e.get('v'))}")
        elif k == "current_source":
            lines.append(f"I_{name} {a} {b} {_src(e.get('waveform'), e.get('i'))}")
        elif k == "switch":
            g = e["gate"]
            period = 1.0 / g["f_sw"]
            if g.get("complementary", False):
                delay, width = g["duty"] * period, (1.0 - g["duty"]) * period
            else:
                delay, width = 0.0, g["duty"] * period
            lines.append(f"VG_{name} g_{name} 0 PULSE(0 1 {delay!r} {EDGE_S} {EDGE_S} {width - EDGE_S!r} {period!r})")
            lines.append(f"S_{name} {a} {b} g_{name} 0 SW_{name}")
            models.append(
                f".model SW_{name} SW(vt=0.5 vh=0 ron={e.get('r_on', 0.0)!r} roff={e.get('r_off', 1e9)!r})"
            )
        else:
            raise ValueError(k)
    lines += models
    vecs = []
    for p in case.probes:
        if p["kind"] == "voltage":
            a, b = p["nodes"]
            va = "0" if a == "0" else f"v({a})"
            vecs.append(va if b == "0" else f"{va}-v({b})")
        else:
            vecs.append(f"i(VS_{p['element']})")
    tstep = float(case.grid[1] - case.grid[0])
    lines += [
        f".options reltol={opts.rel_tol!r} abstol={opts.abs_tol!r} vntol={opts.abs_tol!r} chgtol=1e-16",
        f".tran {tstep!r} {case.t_stop!r} 0 {case.dt_max!r} uic",
        ".control",
        "run",
        "rusage tranpoints traniter trantime",
        f"wrdata {data_file} {' '.join(vecs)}",
        "quit",
        ".endc",
        ".end",
    ]
    return "\n".join(lines) + "\n"


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    data = workdir / "ngspice.dat"
    (workdir / "deck.cir").write_text(deck(case, opts, data.name))
    out, wall, _ = timed_repeat(lambda: run_cmd(["ngspice", "-b", "deck.cir"], workdir, opts.timeout), opts.repeat)
    (workdir / "ngspice.log").write_text(out.stdout + out.stderr)
    raw = np.loadtxt(data, ndmin=2)
    t = raw[:, 0]
    for k, p in enumerate(case.probes):
        y = np.interp(case.grid, t, raw[:, 2 * k + 1])
        y[case.grid < t[0] - 1e-15] = np.nan
        res.samples[p["name"]] = y.tolist()
    res.timings["total_wall_s"] = wall
    m = re.search(r"Transient analysis time = (\S+)", out.stdout)
    if m:
        res.timings["solve_s"] = float(m.group(1))
    for key, pat in (("time_points", r"Transient timepoints = (\d+)"), ("newton_iterations", r"Transient iterations = (\d+)")):
        m = re.search(pat, out.stdout)
        if m:
            res.stats[key] = int(m.group(1))
    return res
