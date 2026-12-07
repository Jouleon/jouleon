"""Adapter for OpenModelica (`omc` script) with the Modelica Standard Library 4.0.0.

Translation of the Jouleon netlist into one flat model `Case` built from MSL components:
- Resistor, Capacitor (v start = v0, fixed), Inductor (i start = i0, fixed): the fixed start
  values are the element initial conditions (`initial_state: element_ic`).
- Sources: Constant/Step/Pulse/Sine Voltage and Current from Modelica.Electrical.Analog.Sources.
- PWM switch: Ideal.IdealClosingSwitch (Ron = r_on, Goff = 1/r_off) driven by a
  Blocks.Sources.BooleanPulse (ideal edges, handled as time events). Phase and dead time are the
  pulse start time and width (`gate_window`); a window that wraps around the period start
  (complementary gate with phase > 0) is an Ideal.IdealOpeningSwitch (closed while its control
  is false) driven by the pulse of the off-window.
- Diode: Ideal.IdealDiode (Ron = r_on, Goff = 1/r_off, Vknee = v_f0), the same piecewise linear
  characteristic as the kernel.
- IGBT: IdealDiode (Ron = r_on, Vknee = v_ce0) in series with an IdealClosingSwitch (Ron = 1 uOhm)
  on the gate pulse: conducts forward only and only with the gate on. Both blocking conductances
  are 2/r_off so that the series off-state conductance is 1/r_off like the kernel's.
- Transformer: Basic.M_Transformer (N windings) with the inductance matrix of the kernel's T model,
  L_kj = L_m n_k n_j + delta_kj L_sigma_k; a winding resistance is a series Basic.Resistor.
- Every node becomes a chain of `connect` statements; probes are plain Real variables
  (pin potential differences or the element current `i`, which is p -> n like Jouleon).
`buildModel` (translate + C compile) and the simulation executable are timed separately; the
executable is integrated by DASSL with `tolerance = rel_tol` and output on the case grid.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

from ..cases import gate_window
from . import Options, ToolResult, run_cmd, timed_repeat, which

NAME = "openmodelica"
SRC = "Modelica.Electrical.Analog.Sources"


def available():
    return which("omc") is not None


def version() -> str:
    p, _ = run_cmd(["omc", "--version"], None, 60)
    return p.stdout.strip().split()[-1] if p.stdout.strip() else "?"


def _f(x) -> str:
    return repr(float(x))


def _source(kind: str, e: dict) -> tuple[str, str]:
    """Component type and modifiers for a voltage (kind 'Voltage') or current ('Current') source."""
    q = "V" if kind == "Voltage" else "I"
    w = e.get("waveform")
    dc = e.get("v" if kind == "Voltage" else "i")
    if w is None or w["kind"] == "dc":
        val = dc if w is None else w["value"]
        return f"{SRC}.Constant{kind}", f"{q}={_f(val)}"
    k = w["kind"]
    if k == "step":
        return f"{SRC}.Step{kind}", f"{q}={_f(w['v1'] - w['v0'])}, offset={_f(w['v0'])}, startTime={_f(w['t0'])}"
    if k == "pulse":
        width_pct = 100.0 * w["width"] / w["period"]
        return (
            f"{SRC}.Pulse{kind}",
            f"{q}={_f(w['v_high'] - w['v_low'])}, width={_f(width_pct)}, "
            f"period={_f(w['period'])}, offset={_f(w['v_low'])}, startTime={_f(w.get('delay', 0.0))}",
        )
    if k == "sine":
        return (
            f"{SRC}.Sine{kind}",
            f"{q}={_f(w['amplitude'])}, f={_f(w['f'])}, phase={_f(w.get('phase', 0.0))}, offset={_f(w.get('offset', 0.0))}",
        )
    raise ValueError(k)


def _gate(name: str, g: dict, mods: str):
    """((switch type, modifiers), BooleanPulse declaration) for a PWM gate. A window inside the
    period closes an IdealClosingSwitch on a pulse of the window; a window that wraps around the
    period start opens an IdealOpeningSwitch on a pulse of the off-window."""
    start, width, period = gate_window(g)
    if start + width <= period * (1.0 + 1e-9):
        sw, (t0, w) = "IdealClosingSwitch", (start, width)
    else:
        sw, (t0, w) = "IdealOpeningSwitch", ((start + width) % period, period - width)
    pulse = f"  Modelica.Blocks.Sources.BooleanPulse G_{name}(width={_f(100.0 * w / period)}, period={_f(period)}, startTime={_f(t0)});"
    return (sw, mods), pulse


def model(case) -> str:
    decl, eqs = [], []
    pins: dict[str, list[str]] = {}

    def attach(node, pin):
        pins.setdefault(node, []).append(pin)

    decl.append("  Modelica.Electrical.Analog.Basic.Ground gnd;")
    attach("0", "gnd.p")
    for e in case.elements():
        k, name = e["kind"], e["name"]
        inst = f"{k[0].upper()}_{name}"
        if k == "resistor":
            decl.append(f"  Modelica.Electrical.Analog.Basic.Resistor {inst}(R={_f(e['r'])});")
        elif k == "capacitor":
            decl.append(
                f"  Modelica.Electrical.Analog.Basic.Capacitor {inst}(C={_f(e['c'])}, v(start={_f(e.get('v0', 0.0))}, fixed=true));"
            )
        elif k == "inductor":
            decl.append(
                f"  Modelica.Electrical.Analog.Basic.Inductor {inst}(L={_f(e['l'])}, i(start={_f(e.get('i0', 0.0))}, fixed=true));"
            )
        elif k == "voltage_source":
            typ, mods = _source("Voltage", e)
            decl.append(f"  {typ} {inst}({mods});")
        elif k == "current_source":
            typ, mods = _source("Current", e)
            decl.append(f"  {typ} {inst}({mods});")
        elif k == "switch":
            sw, gate = _gate(name, e["gate"], f"Ron={_f(e['r_on'])}, Goff={_f(1.0 / e.get('r_off', 1e9))}")
            decl.append(f"  Modelica.Electrical.Analog.Ideal.{sw[0]} {inst}({sw[1]});")
            decl.append(gate)
            eqs.append(f"  connect(G_{name}.y, {inst}.control);")
        elif k == "diode":
            decl.append(
                f"  Modelica.Electrical.Analog.Ideal.IdealDiode {inst}(Ron={_f(e['r_on'])}, "
                f"Goff={_f(1.0 / e.get('r_off', 1e9))}, Vknee={_f(e['v_f0'])});"
            )
        elif k == "igbt":
            goff = _f(2.0 / e.get("r_off", 1e9))
            decl.append(
                f"  Modelica.Electrical.Analog.Ideal.IdealDiode {inst}(Ron={_f(e['r_on'])}, Goff={goff}, Vknee={_f(e['v_ce0'])});"
            )
            sw, gate = _gate(name, e["gate"], f"Ron=1e-6, Goff={goff}")
            decl.append(f"  Modelica.Electrical.Analog.Ideal.{sw[0]} S_{name}({sw[1]});")
            decl.append(gate)
            eqs.append(f"  connect(G_{name}.y, S_{name}.control);")
            eqs.append(f"  connect({inst}.n, S_{name}.p);")
        elif k == "transformer":
            ws = [e] + [w for w in case.elements() if w["kind"] == "winding" and w["transformer"] == name]
            ratio = [w["turns"] / e["turns"] for w in ws]
            diag = [e["l_m"] * ratio[j] ** 2 + w["l_leak"] for j, w in enumerate(ws)]
            packed = [
                diag[r_] if r_ == c_ else e["l_m"] * ratio[r_] * ratio[c_]
                for r_ in range(len(ws)) for c_ in range(r_, len(ws))
            ]
            i0 = [w.get("i0", 0.0) for w in ws]
            start = f", i(start={{{', '.join(_f(x) for x in i0)}}})" if any(i0) else ""
            decl.append(
                f"  Modelica.Electrical.Analog.Basic.M_Transformer {inst}(N={len(ws)}, "
                f"L={{{', '.join(_f(x) for x in packed)}}}{start});"
            )
            for j, w in enumerate(ws):
                w["_inst"], w["_ipath"] = inst, f"{inst}.i[{j + 1}]"
                pa, pb = f"{inst}.p[{j + 1}]", f"{inst}.n[{j + 1}]"
                if w.get("r", 0.0) > 0.0:
                    decl.append(f"  Modelica.Electrical.Analog.Basic.Resistor R_{w['name']}(R={_f(w['r'])});")
                    attach(w["nodes"][0], f"R_{w['name']}.p")
                    eqs.append(f"  connect(R_{w['name']}.n, {pa});")
                else:
                    attach(w["nodes"][0], pa)
                attach(w["nodes"][1], pb)
            continue
        elif k == "winding":
            continue  # created with its transformer element
        else:
            raise ValueError(k)
        e["_inst"] = inst
        attach(e["nodes"][0], f"{inst}.p")
        attach(e["nodes"][1], f"{inst}.n" if k != "igbt" else f"S_{name}.n")
    for node, plist in pins.items():
        for a, b in zip(plist, plist[1:]):
            eqs.append(f"  connect({a}, {b});")

    def pot(node):
        return "0.0" if node == "0" else f"{pins[node][0]}.v"

    for p in case.probes:
        if p["kind"] == "voltage":
            a, b = p["nodes"]
            decl.append(f"  Real {p['name']} = {pot(a)} - {pot(b)};")
        else:
            el = case.element(p["element"])
            decl.append(f"  Real {p['name']} = {el.get('_ipath', el['_inst'] + '.i')};")
    for e in case.elements():
        e.pop("_inst", None)
        e.pop("_ipath", None)
    return "model Case\n" + "\n".join(decl) + "\nequation\n" + "\n".join(eqs) + "\nend Case;\n"


def script(case, opts: Options) -> str:
    msl = os.environ.get("XSIM_MSL_DIR")
    load = (
        f'loadFile("{msl}/Complex.mo"); loadFile("{msl}/ModelicaServices 4.0.0/package.mo"); '
        f'loadFile("{msl}/Modelica 4.0.0/package.mo");'
    ) if msl else 'loadModel(Modelica, {"4.0.0"});'
    filt = "|".join(p["name"] for p in case.probes)
    return f"""{load} getErrorString();
loadFile("case.mo"); getErrorString();
buildModel(Case, startTime=0.0, stopTime={_f(case.t_stop)}, numberOfIntervals={len(case.grid) - 1},
  tolerance={_f(opts.rel_tol)}, method="dassl", outputFormat="csv", variableFilter="{filt}");
getErrorString();
"""


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    (workdir / "case.mo").write_text(model(case))
    (workdir / "build.mos").write_text(script(case, opts))
    build, t_build = run_cmd(["omc", "build.mos"], workdir, opts.timeout)
    (workdir / "build.log").write_text(build.stdout + build.stderr)
    exe = workdir / "Case"
    if not exe.exists():
        raise RuntimeError("buildModel produced no executable:\n" + build.stdout[-3000:])
    # -maxStepSize limits DASSL like dt_max limits the other solvers; -lv LOG_STATS prints the
    # solver statistics and the time spent in the integrator.
    cmd = [str(exe), f"-maxStepSize={case.dt_max!r}", "-lv=LOG_STATS"]
    out, t_run, _ = timed_repeat(lambda: run_cmd(cmd, workdir, opts.timeout), opts.repeat)
    (workdir / "run.log").write_text(out.stdout + out.stderr)
    import csv

    with open(workdir / "Case_res.csv") as f:
        rows = list(csv.reader(f))
    head = [h.strip('"') for h in rows[0]]
    data = np.array([[float(x) for x in r] for r in rows[1:] if r])
    t = data[:, head.index("time")]
    for p in case.probes:
        res.samples[p["name"]] = np.interp(case.grid, t, data[:, head.index(p["name"])]).tolist()
    res.timings["build_s"] = t_build
    res.timings["total_wall_s"] = t_build + t_run
    res.timings["run_wall_s"] = t_run
    m = re.search(r"([\d.e+-]+)s\s*\[\s*[\d.]+%\]\s*simulation", out.stdout)
    if m:
        res.timings["solve_s"] = float(m.group(1))
    for key, pat in (("steps", r"(\d+) steps taken"), ("rhs_evaluations", r"(\d+) calls of functionODE"), ("jacobian_evaluations", r"(\d+) evaluations of jacobian")):
        m = re.search(pat, out.stdout)
        if m:
            res.stats[key] = int(m.group(1))
    return res
