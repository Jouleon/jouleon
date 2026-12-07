"""Adapter for Julia + ModelingToolkit (acausal model, solved with OrdinaryDiffEq).

The adapter writes one Julia script per case that builds the circuit from the components in
`julia/XsimComponents.jl` (Pin/OnePort/Resistor/... written with the MTK DSL), simplifies it
(`mtkcompile` / `structural_simplify`), and solves it with Rodas5P (stiff, L-stable Rosenbrock)
at reltol = rel_tol, abstol = abs_tol, dtmax = dt_max, output on the case grid and `tstops` at
every switching edge. Diode and IGBT are the piecewise linear `ifelse` characteristics of the kernel,
a transformer is a group of `Winding` components whose mutual voltages are tied by equations
(inductance matrix of the kernel's T model). Circuits with more than 50 states use a sparse Jacobian,
as an MTK user would for a large network. Measured with MTK 10 on GitHub (README, "Known limits", #264):
R/L/C, thermal ladders and the transformer match the references; the switched cases (PWM switch,
diode, IGBT as `ifelse` without events) stop with `Unstable` and need event-driven components.

The script reports its own timings: package load, model build + simplify, problem setup (code
generation), the first solve (JIT compilation included) and the median of warm solves.
Environment: `XSIM_JULIA` (julia binary, default `julia`), `XSIM_JULIA_PROJECT` (project with
ModelingToolkit and OrdinaryDiffEq, default benchmarks/xsim/julia).
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

import numpy as np

from ..cases import gate_window
from . import Options, ToolResult, run_cmd

NAME = "julia-mtk"
JULIA_DIR = Path(__file__).resolve().parents[2] / "julia"


def _julia():
    return os.environ.get("XSIM_JULIA", "julia")


def _project():
    return os.environ.get("XSIM_JULIA_PROJECT", str(JULIA_DIR))


def available():
    return shutil.which(_julia()) is not None


_VERSION = None


def version() -> str:
    global _VERSION
    if _VERSION is None:
        code = 'import Pkg; v = Pkg.dependencies(); for (_, p) in v; p.name in ("ModelingToolkit", "OrdinaryDiffEq") && println(p.name, " ", p.version); end; println("julia ", VERSION)'
        p, _ = run_cmd([_julia(), f"--project={_project()}", "-e", code], None, 600)
        parts = dict(line.split(" ", 1) for line in p.stdout.strip().splitlines() if " " in line)
        _VERSION = f"Julia {parts.get('julia', '?')}, MTK {parts.get('ModelingToolkit', '?')}, OrdinaryDiffEq {parts.get('OrdinaryDiffEq', '?')}"
    return _VERSION


def _f(x) -> str:
    return repr(float(x))


def _fn(w: dict | None, dc) -> str:
    """Julia anonymous function of the symbolic time `tt` for a source waveform."""
    if w is None or w["kind"] == "dc":
        return f"tt -> {_f(dc if w is None else w['value'])}"
    k = w["kind"]
    if k == "step":
        return f"tt -> ifelse(tt >= {_f(w['t0'])}, {_f(w['v1'])}, {_f(w['v0'])})"
    if k == "pulse":
        return (
            f"tt -> {_f(w['v_low'])} + ({_f(w['v_high'] - w['v_low'])}) * "
            f"gate_r(tt, {_f(w.get('delay', 0.0))}, {_f(w['period'])}, {_f(w['width'])}, 1.0, 0.0)"
        )
    if k == "sine":
        return f"tt -> {_f(w.get('offset', 0.0))} + {_f(w['amplitude'])} * sin(2pi * {_f(w['f'])} * tt + {_f(w.get('phase', 0.0))})"
    raise ValueError(k)


def script(case, opts: Options, out_csv: str) -> str:
    comps, eqs, u0, extra_eqs = [], [], [], []
    pins: dict[str, list[str]] = {}
    comps.append("@named gnd = Ground()")
    pins.setdefault("0", []).append("gnd.g")
    for e in case.elements():
        k, name = e["kind"], e["name"]
        v = f"c_{name}"
        if k == "resistor":
            comps.append(f"@named {v} = Resistor(R = {_f(e['r'])})")
        elif k == "capacitor":
            comps.append(f"@named {v} = Capacitor(C = {_f(e['c'])})")
            u0.append(f"{v}.vc => {_f(e.get('v0', 0.0))}")
        elif k == "inductor":
            comps.append(f"@named {v} = Inductor(L = {_f(e['l'])})")
            u0.append(f"{v}.il => {_f(e.get('i0', 0.0))}")
        elif k == "voltage_source":
            comps.append(f"@named {v} = VSource({_fn(e.get('waveform'), e.get('v'))})")
        elif k == "current_source":
            comps.append(f"@named {v} = ISource({_fn(e.get('waveform'), e.get('i'))})")
        elif k == "switch":
            start, width, period = gate_window(e["gate"])
            comps.append(
                f"@named {v} = PwmSwitch({_f(start)}, {_f(period)}, {_f(width)}, {_f(e['r_on'])}, {_f(e.get('r_off', 1e9))})"
            )
        elif k == "diode":
            comps.append(f"@named {v} = Diode({_f(e['v_f0'])}, {_f(e['r_on'])}, {_f(e.get('r_off', 1e9))})")
        elif k == "igbt":
            start, width, period = gate_window(e["gate"])
            comps.append(
                f"@named {v} = Igbt({_f(start)}, {_f(period)}, {_f(width)}, {_f(e['v_ce0'])}, {_f(e['r_on'])}, {_f(e.get('r_off', 1e9))})"
            )
        elif k == "transformer":
            ws = [e] + [w for w in case.elements() if w["kind"] == "winding" and w["transformer"] == e["name"]]
            ratio = [w["turns"] / e["turns"] for w in ws]
            diag = [e["l_m"] * ratio[j] ** 2 + w["l_leak"] for j, w in enumerate(ws)]
            for j, w in enumerate(ws):
                comps.append(f"@named c_{w['name']} = Winding(L = {_f(diag[j])}, R = {_f(w.get('r', 0.0))})")
                u0.append(f"c_{w['name']}.il => {_f(w.get('i0', 0.0))}")
                mutual = " + ".join(
                    f"{_f(e['l_m'] * ratio[j] * ratio[m])} * D(c_{ws[m]['name']}.il)" for m in range(len(ws)) if m != j
                )
                extra_eqs.append(f"c_{w['name']}.vm ~ {mutual}")
        elif k == "winding":
            pass  # created with its transformer
        else:
            raise ValueError(k)
        pins.setdefault(e["nodes"][0], []).append(f"{v}.p")
        pins.setdefault(e["nodes"][1], []).append(f"{v}.n")
    for plist in pins.values():
        eqs.append(f"connect({', '.join(plist)})")
    eqs.extend(extra_eqs)

    def pot(node):
        return "0.0" if node == "0" else f"{pins[node][0]}.v"

    probes = []
    for p in case.probes:
        if p["kind"] == "voltage":
            a, b = p["nodes"]
            probes.append(f"{pot(a)} - {pot(b)}" if b != "0" else pot(a))
        else:
            probes.append(f"c_{p['element']}.i")
    names = ",".join(p["name"] for p in case.probes)
    comp_names = ["gnd"] + [f"c_{e['name']}" for e in case.elements()]
    edges = case.switching_edges()
    grid = ", ".join(_f(x) for x in case.grid)
    nl = "\n"
    return f"""# Generated by benchmarks/xsim (case {case.id}); do not edit.
t_start = time()
include({json.dumps(str(JULIA_DIR / 'XsimComponents.jl'))})
using .XsimComponents
using ModelingToolkit, OrdinaryDiffEq
using Statistics: median
const simplify_sys = isdefined(ModelingToolkit, :mtkcompile) ? ModelingToolkit.mtkcompile : ModelingToolkit.structural_simplify
const SysT = isdefined(ModelingToolkit, :System) ? ModelingToolkit.System : ModelingToolkit.ODESystem
t_load = time() - t_start

t_build = @elapsed begin
{nl.join(comps)}
    eqs = [
        {(','+nl+'        ').join(eqs)}
    ]
    # Initial element states as defaults of the unsimplified model, so they survive alias
    # elimination (an inductor current can stop being a state after simplification).
    u0 = [{', '.join(u0)}]
    @named model = SysT(eqs, t; systems = [{', '.join(comp_names)}], defaults = Dict(u0))
    sys = simplify_sys(model)
end
n_states = length(isdefined(ModelingToolkit, :unknowns) ? ModelingToolkit.unknowns(sys) : ModelingToolkit.states(sys))
grid = [{grid}]
edges = Float64[{', '.join(_f(x) for x in edges)}]
t_setup = @elapsed prob = ODEProblem(sys, [], (0.0, {_f(case.t_stop)}); jac = true, sparse = n_states > 50)
solve_case() = solve(prob, Rodas5P(); reltol = {_f(opts.rel_tol)}, abstol = {_f(opts.abs_tol)},
    dtmax = {_f(case.dt_max)}, saveat = grid, tstops = edges, d_discontinuities = edges, maxiters = 10^6)
t_first = @elapsed sol = solve_case()
string(sol.retcode) == "Success" || error("solve failed: $(sol.retcode)")
warm = [@elapsed(solve_case()) for _ in 1:{max(1, opts.repeat)}]
cols = [sol[x] for x in [{', '.join(probes)}]]
open({json.dumps(out_csv)}, "w") do io
    println(io, "t,{names}")
    for k in eachindex(sol.t)
        println(io, join([sol.t[k]; [c[k] for c in cols]], ","))
    end
end
println("XSIM n_states=", n_states, " steps=", sol.stats.naccept, " rejected=", sol.stats.nreject,
    " t_load=", t_load, " t_build=", t_build, " t_setup=", t_setup, " t_first=", t_first,
    " t_warm=", median(warm))
"""


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    csv = workdir / "mtk.csv"
    (workdir / "case.jl").write_text(script(case, opts, str(csv)))
    out, wall = run_cmd([_julia(), f"--project={_project()}", "case.jl"], workdir, opts.timeout)
    (workdir / "julia.log").write_text(out.stdout + out.stderr)
    m = re.search(r"XSIM (.*)", out.stdout)
    if not m:
        raise RuntimeError("no XSIM line in the Julia output:\n" + out.stdout[-2000:])
    kv = dict(x.split("=", 1) for x in m.group(1).split())
    data = np.loadtxt(csv, delimiter=",", skiprows=1, ndmin=2)
    for k, p in enumerate(case.probes):
        res.samples[p["name"]] = np.interp(case.grid, data[:, 0], data[:, k + 1]).tolist()
    res.timings.update(
        total_wall_s=wall,
        load_s=float(kv["t_load"]),
        build_s=float(kv["t_build"]),
        setup_s=float(kv["t_setup"]),
        first_solve_s=float(kv["t_first"]),
        solve_s=float(kv["t_warm"]),
    )
    res.stats.update(states=int(kv["n_states"]), steps=int(kv["steps"]), rejected=int(kv["rejected"]))
    return res
