"""Adapter for GeckoCIRCUITS (https://github.com/geckocircuits/GeckoCIRCUITS, GPL-3.0), a Java
circuit simulator for power electronics with a fixed time step.

The program has a graphical interface only. The small driver `gecko/GeckoBatch.java` opens a
circuit file and simulates it through the program's scripting interface; an Xvfb display takes the
window that is never shown. GeckoCIRCUITS stays an external program: nothing of it is part of this
repository, `setup-linux.sh` builds it from source.

Translation of the Jouleon netlist into a circuit file (`.ipes`, gzipped text). Components sit on a
grid without wires, equal terminal labels are the connections:
- R, L (i0), C (v0), DC and sine sources map 1:1. The program's sine is A sin(2 pi f t - phase),
  phase in degrees.
- A PWM switch is an ideal switch (r_on, r_off) with a gate block; a diode and an IGBT are the
  program's own piecewise linear devices (forward voltage, r_on, r_off; the IGBT conducts forward
  and only while its gate is on), the same characteristic as in the kernel.
- A gate signal is `sin(...) > cos(pi width/T)`, built from a sine source, a constant and a
  comparator. The program's own rectangle source adds up a triangle step by step and cuts it off at
  its peaks, which makes every period a whole number of steps longer where the peak misses the step
  grid; the sine is computed from the time and has no such drift. All switching edges lie half a step
  away from the evaluation times, so rounding cannot move them.
- A transformer becomes one coupled inductor per winding and a coupling block per winding pair, with
  the values of the ngspice deck; a winding resistance is a series resistor.
- Voltmeter and ammeter blocks feed one scope, which makes the program record them.

Time step. The program has no error control, so `rel_tol` and `abs_tol` do not apply. For the other
tools `dt_max` is an upper limit and the tolerances shorten the steps where needed, above all after
t = 0 and at the switching edges; a fixed step has to be short everywhere instead. Every case gets the
same rule: `dt_max / k` with the smallest whole k >= 10 that puts every gate edge on the step grid
(`time_step`). Integration: trapezoidal rule, as in the kernel and ngspice. The program does not
restart it after a jump, so its error is of first order in the step after t = 0 and at switching edges.

Time axis. The program solves its first step, from t = 0 to t = dt, under the time label 0 and
evaluates the sources of a step at its label. The gate blocks act one step later: during the first
step every switch is off. So, with n = 0, 1, 2 ... for the label n dt:
- circuit without gates: the values of label n dt belong to the time (n + 1) dt. The adapter adds dt
  to the time axis and advances every sine by one step.
- circuit with gates: the first step passes with every switch off. In a converter whose sources feed
  the circuit through its switches nothing but leakage happens in it from zero initial
  values, so the labels are the time. A circuit that starts without its switches (boost converter) would
  come out one step early: `check_idle` stops such a case, and a sine source next to gates is refused.
Without this the comparison would show an offset of one step instead of the solver's error.
"""

from __future__ import annotations

import atexit
import functools
import gzip
import math
import os
import re
import select
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from ..cases import GATED_KINDS, gate_window
from . import Options, ToolResult, run_cmd, timed_repeat, which
from .ngspice import _inductances

NAME = "geckocircuits"
DRIVER = Path(__file__).resolve().parents[2] / "gecko" / "GeckoBatch.java"
SOLVER = 1  # `solverType` of the circuit file: 0 backward Euler, 1 trapezoidal, 2 Gear-Shichman
MAX_STEP_DIVISOR = 1000  # largest k for the time step dt_max / k; the smallest is Options.step_divisor
NONE = "NIX_NIX_NIX"  # the file format's word for an empty entry
MAX_ELEMENTS = 300  # joining 2001 components to a netlist takes the program more than 100 s
COMMAND_TIMEOUT = 120.0  # s; a run takes a few seconds, a hanging program must not eat the time of a CI job
# Largest value at label 0 of a gated circuit, relative to the peak of the signal: a tenth of the tightest
# case tolerance. Leakage in the present cases: 1.1e-5 (diode-buck); a boost inductor would be near 1e-3.
IDLE = 1e-4
R_OFF_MIN = 1e4  # Ohm; the program takes a diode or IGBT below this resistance for conducting
SPACING = 6  # grid distance of two components, more than the length of one


def _jar() -> Path | None:
    p = os.environ.get("XSIM_GECKO_JAR")
    return Path(p) if p and Path(p).is_file() else None


def _java(name: str) -> str | None:
    """`java` or `javac` of XSIM_JAVA_HOME, else from the PATH."""
    home = os.environ.get("XSIM_JAVA_HOME")
    return which(str(Path(home) / "bin" / name) if home else name)


def available():
    return _jar() is not None and bool(_java("java") and _java("javac") and which("Xvfb"))


@functools.lru_cache(maxsize=None)
def version() -> str:
    """Commit the jar was built from (file `commit` next to it, written by setup-linux.sh) and Java."""
    f = _jar().with_name("commit")
    java = re.search(r'version "([^"]+)"', run_cmd([_java("java"), "-version"], None, 60)[0].stderr)
    return f"{f.read_text().strip()[:12] if f.is_file() else '?'} (Java {java.group(1) if java else '?'})"


@functools.lru_cache(maxsize=None)
def _driver_classes() -> str:
    out = tempfile.TemporaryDirectory(prefix="xsim-gecko-")
    atexit.register(out.cleanup)
    run_cmd([_java("javac"), "-cp", str(_jar()), "-d", out.name, str(DRIVER)], None, 300)
    return out.name


@functools.lru_cache(maxsize=None)
def _display() -> str:
    """Display of an X server without a screen, started once per benchmark run."""
    r, w = os.pipe()
    p = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1280x1024x24", "-nolisten", "tcp"],
                         pass_fds=(w,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(p.terminate)
    os.close(w)
    with os.fdopen(r) as f:
        ready, _, _ = select.select([f], [], [], 30.0)
        number = f.readline().strip() if ready else ""  # empty if the server ended without a display
    if not number:
        raise RuntimeError("Xvfb did not start")
    return f":{number}"


def time_step(case, k_min: int = Options.step_divisor) -> float:
    """Largest step dt_max / k (k = k_min, k_min + 1, ...) in s that has every gate edge on the step grid."""
    windows = [gate_window(e["gate"]) for e in case.elements() if e["kind"] in GATED_KINDS]
    for k in range(k_min, MAX_STEP_DIVISOR + 1):
        dt = case.dt_max / k
        if all(abs(x / dt - round(x / dt)) < 1e-6 for w in windows for x in w):
            return dt
    raise ValueError(f"{case.id}: no step dt_max / k up to k = {MAX_STEP_DIVISOR} hits every gate edge")


def _lk(typ: int, name: str, a: str, b: str, par: list, strings=(), extra=()) -> list:
    """One power-circuit component with its terminals a (first) and b."""
    s = list(strings) + [NONE] * (2 - len(strings))
    return ["<ElementLK>", f"labelAnfangsKnoten[] /{a}", f"labelEndKnoten[] /{b}", "enabledShorted 1", f"typ {typ}",
            "uniqueObjectIdentifier {id}", "x {x}", "y {y}", "parameter[] " + " ".join(repr(float(p)) for p in par),
            f"parameterString[] /{s[0]}/{s[1]}/0", "nameOpt[] " + f"/{NONE}" * len(par), "orientierung 503",
            f"idStringDialog {name}", "dxTxt 1.0", "dyTxt 1.0", *extra, "<\\ElementLK>"]


def _control(typ: int, name: str, inputs: list, outputs: list, par=(), strings=(), extra=()) -> list:
    s = list(strings) + [NONE] * (2 - len(strings))
    return ["<ElementCONTROL>", "labelAnfangsKnoten[] " + "".join(f"/{x}" for x in inputs),
            "labelEndKnoten[] " + "".join(f"/{x}" for x in outputs), "enabledShorted 1", f"typ {typ}",
            "uniqueObjectIdentifier {id}", "x {x}", "y {y}", "parameter[] " + " ".join(repr(float(p)) for p in par),
            f"parameterString[] /{s[0]}/{s[1]}/0", "nameOpt[] null", "orientierung 503", f"idStringDialog {name}",
            "dxTxt 1.0", "dyTxt 1.0", *extra, "<\\ElementCONTROL>"]


def _source(typ: int, name: str, a: str, b: str, w: dict | None, dc: float | None, shift: float) -> list:
    """Voltage (typ 4) or current source (typ 5); `shift` in s is added to the time of a sine."""
    if w is None or w["kind"] == "dc":
        v = float(dc if w is None else w["value"])
        par = [401, v] + [0.0] * 18 + [v]
        return _lk(typ, name, a, b, par, extra=[f"amplitude {v!r}", "phaseDegrees 0.0"])
    if w["kind"] == "sine":
        phase = -math.degrees(w.get("phase", 0.0) + 2.0 * math.pi * w["f"] * shift)
        # The program computes a current source as -(A sin) + offset, i.e. the offset against the arrow.
        offset = w.get("offset", 0.0) * (1.0 if typ == 4 else -1.0)
        par = [402, 0.0, w["f"], offset, phase] + [0.0] * 15 + [w["amplitude"]]
        return _lk(typ, name, a, b, par, extra=[f"amplitude {w['amplitude']!r}", f"phaseDegrees {phase!r}"])
    raise ValueError(f"waveform {w['kind']} has no GeckoCIRCUITS translation yet")


def _gate(name: str, g: dict, dt: float) -> list:
    """Blocks of one gate signal. The value computed under the label t acts in the step from t to
    t + dt, so it is that of the window at t + dt/2: high while the sine, which peaks in the middle of
    the window, is above its value at the edges."""
    start, width, period = gate_window(g)
    phase = math.pi / 2.0 + 2.0 * math.pi * (dt / 2.0 - start - width / 2.0) / period
    return [
        _control(4, f"SIN_{name}", [], [f"s_{name}"], [402, 1.0, 1.0 / period, 0.0, -math.degrees(phase), 0.5, 0.0, 0.0],
                 extra=["version170 true", "datnamXY not_defined"]),
        _control(3, f"CONST_{name}", [], [f"c_{name}"], [math.cos(math.pi * width / period)]),
        _control(46, f"GT_{name}", [f"s_{name}", f"c_{name}"], [f"g_{name}"]),
        _control(6, f"GATE_{name}", [f"g_{name}"], [], [1.0], [name]),
    ]


def signals(case) -> list:
    """Label of the recorded signal of every probe."""
    return [f"p_{p['name']}" for p in case.probes]


def is_gated(case) -> bool:
    return any(e["kind"] in GATED_KINDS for e in case.elements())


def time_axis(labels, gated: bool, dt: float) -> np.ndarray:
    """Time in s of the values recorded under `labels` (module text, "Time axis")."""
    return np.asarray(labels, dtype=float) + (0.0 if gated else dt)


def check_idle(first, values) -> None:
    """Stop if a gated circuit did more than leak in its first step, in which every switch is off.
    `first` = signals at label 0, `values` = all rows of the signals."""
    if (np.abs(first) > IDLE * np.max(np.abs(values), axis=0)).any():
        raise RuntimeError("the circuit starts while every switch is still off: the time axis would be one step early")


def circuit(case, dt: float, steps: int) -> str:
    """Text of the circuit file (before compression)."""
    gated = is_gated(case)
    if case.size > MAX_ELEMENTS:
        raise ValueError(f"{case.size} elements, the adapter stops at {MAX_ELEMENTS} (netlist set-up of the program too slow)")
    if gated and any(e.get(k, 0.0) != 0.0 for e in case.elements() for k in ("v0", "i0")):
        raise ValueError(f"{case.id}: gates with non-zero initial values have no GeckoCIRCUITS translation "
                         "(every switch is off during the first step)")
    if gated and any((e.get("waveform") or {}).get("kind") == "sine" for e in case.elements()):
        raise ValueError(f"{case.id}: gates together with a sine source have no GeckoCIRCUITS translation")
    shift = 0.0 if gated else dt
    coupled = _inductances(case)
    power, control = [], []
    for e in case.elements():
        name, k = e["name"], e["kind"]
        a, b = (f"n_{x}" for x in e["nodes"])
        if k == "resistor":
            power.append(_lk(1, name, a, b, [e["r"], 0.0, 0.0]))
        elif k == "inductor":
            power.append(_lk(2, name, a, b, [e["l"], e.get("i0", 0.0), 0.0, 0.0, 0.0]))
        elif k == "capacitor":
            power.append(_lk(3, name, a, b, [e["c"], e.get("v0", 0.0)] + [0.0] * 4 + [e["c"], e["c"], 0.0, 0.0, 0.0]))
        elif k == "voltage_source":
            power.append(_source(4, name, a, b, e.get("waveform"), e.get("v"), shift))
        elif k == "current_source":
            power.append(_source(5, name, a, b, e.get("waveform"), e.get("i"), shift))
        elif k == "switch":
            r_on, r_off = e["r_on"], e.get("r_off", 1e9)
            power.append(_lk(7, name, a, b, [r_off, r_on, r_off] + [0.0] * 9 + [1.0], [f"GATE_{name}"]))
            control += _gate(name, e["gate"], dt)
        elif k in ("diode", "igbt"):
            v_f, r_on, r_off = e["v_f0" if k == "diode" else "v_ce0"], e["r_on"], e.get("r_off", 1e9)
            if not r_on < R_OFF_MIN < r_off:
                raise ValueError(f"{name}: GeckoCIRCUITS needs r_on < {R_OFF_MIN:.0f} Ohm < r_off")
            par = [r_off, v_f, r_on, r_off] + [0.0] * 8 + [1.0]
            power.append(_lk(6 if k == "diode" else 10, name, a, b, par, [f"GATE_{name}"] if k == "igbt" else []))
            if k == "igbt":
                control += _gate(name, e["gate"], dt)
        elif k in ("transformer", "winding"):
            if e.get("r", 0.0) > 0.0:
                power.append(_lk(1, f"R_{name}", a, f"x_{name}", [e["r"], 0.0, 0.0]))
                a = f"x_{name}"
            power.append(_lk(12, name, a, b, [coupled[name][0], e.get("i0", 0.0), 0.0, 0.0, 0.0]))
        else:
            raise ValueError(k)
    for name, (_, partners) in coupled.items():
        for other, kk in partners:
            power.append(_lk(9, f"K_{name}_{other}", "", "", [kk] + [0.0] * 6, [name, other]))
    for p, label in zip(case.probes, signals(case)):
        if p["kind"] == "voltage":
            control.append(_control(1, f"VOLT_{p['name']}", [], [label], [0.0], [f"n_{x}" for x in p["nodes"]]))
        else:
            control.append(_control(2, f"AMP_{p['name']}", [], [label], [], [p["element"]]))
    control.append(_control(5, "SCOPE", signals(case), [], extra=[f"tn {len(case.probes)}"]))

    # Grid positions: the power circuit in the upper left square, the control blocks to its right.
    columns = math.ceil(math.sqrt(len(power)))
    lines, uid = [], 0
    for key, blocks, x0, cols in (("e", power, SPACING, columns), ("c", control, SPACING * (columns + 2), 4)):
        lines.append(f"{'element' if key == 'e' else 'control'}ANZAHL {len(blocks)}")
        for i, block in enumerate(blocks):
            uid += 1
            pos = {"{id}": uid, "{x}": x0 + SPACING * (i % cols), "{y}": SPACING * (1 + i // cols)}
            lines.append(f"{key} ({i})")
            lines += [re.sub(r"\{(id|x|y)\}", lambda m: str(pos[m.group(0)]), ln) for ln in block]
    size = SPACING * (max(columns, len(control) // 4) + 40)
    lines += [
        "thermANZAHL 0", "optimizerName[] ", "optimizerValue[] ",
        f"tDURATION {(steps + 2) * dt!r}", f"dt {dt!r}", "tPAUSE -1.0", "T_pre -1.0", f"dt_pre {dt!r}",
        f"solverType {SOLVER}", "path circuit.ipes", "dpix 16", "fontSize 10", "fontTyp Dialog.plain", "fensterWidth 800",
        "fensterHeight 600", f"worksheetSizeX {size}", f"worksheetSizeY {size}", "FileVersion 170", "UniqueFileId 1",
    ]
    return "\n".join(lines) + "\n"


def _times(log: str) -> list:
    return [float(x) for x in re.findall(r"^solve_s (\S+)$", log, re.M)]


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    dt = time_step(case, opts.step_divisor)
    steps = math.ceil(case.t_stop / dt - 1e-6) + 3  # the program does not hand out the last points
    (workdir / "circuit.txt").write_text(circuit(case, dt, steps))
    with gzip.open(workdir / "circuit.ipes", "wt", encoding="utf-8") as f:
        f.write((workdir / "circuit.txt").read_text())
    env = {**os.environ, "DISPLAY": _display()}

    def command(runs):
        return run_cmd(
            [_java("java"), "-Xmx3G", "-Dpolyglot.js.nashorn-compat=true", f"-Duser.home={workdir}", "-cp",
             f"{_jar()}{os.pathsep}{_driver_classes()}", "GeckoBatch", str(workdir / "circuit.ipes"),
             str(workdir / "gecko.txt"), ",".join(signals(case)), str(steps), str(runs)],
            workdir, min(opts.timeout, COMMAND_TIMEOUT), env)

    command_once = functools.partial(command, 1)
    out, wall, _ = timed_repeat(command_once, opts.repeat)
    first = _times(out.stdout)[0]
    warm, _ = command(max(opts.repeat, 3) + 1)  # solver time without the JIT compilation of the first run
    (workdir / "gecko.log").write_text(warm.stdout + warm.stderr)
    raw = np.loadtxt(workdir / "gecko.txt", ndmin=2)
    gated = is_gated(case)
    t = time_axis(raw[:, 0], gated, dt)
    if t[-1] < case.t_stop - 0.5 * dt or not np.isfinite(raw).all():
        raise RuntimeError(f"incomplete result: last time {t[-1]} s of {case.t_stop} s")
    if gated:
        check_idle(raw[0, 1:], raw[:, 1:])
    for k, p in enumerate(case.probes):
        y = np.interp(case.grid, t, raw[:, k + 1])
        y[case.grid < t[0] - 1e-6 * dt] = np.nan
        res.samples[p["name"]] = y.tolist()
    res.timings.update(total_wall_s=wall, solve_s=float(np.median(_times(warm.stdout)[1:])), first_solve_s=first)
    res.stats.update(steps=steps, dt_s=dt)
    return res
