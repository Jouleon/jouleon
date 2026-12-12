"""Adapter for the Jouleon kernel through the SPICE import, for netlists with a transformer.

The tool `transient_simulate` (CLI `jouleon transient`) takes only two-terminal elements; the
kernel's `Transformer` / `Winding` elements are reachable through the schematic tools, which read
a SPICE netlist (`K` coupling cards, mapping documented in `jouleon-io/src/spice.rs`). So for a case
with a transformer this adapter

1. writes the case as a SPICE netlist in the importer's subset (R, C, L, V, I, S + PULSE gate
   source, D, K),
2. lets `jouleon schematic --from-spice --json` place it (the schematic is the input of the next
   step), and
3. runs `jouleon schematic <schematic> --simulate <options> --json` with the same options
   (`t_stop`, `dt_max`, tolerances, probes, `sample_times`) as the other cases. Only this last
   command is timed: total time = wall time of the process; solver time = `compute_time_s` the
   CLI measures with `--timing` around the tool call (schematic to nets, transient solve, building
   the result; no process start, file I/O or printing).

The simulation is the same kernel call (`Circuit::switching_transient`) as for `transient_simulate`.
The transformer (2 to 4 windings) is written in the importer's k = 1 form: per winding a coupled
inductor L_<name>.m<k> = (N_k/N_1)^2 L_m with `NT = N_k` in series with an uncoupled leakage inductor
(and a resistor R_<name>.r<k> for the winding resistance), one `K` card with k = 1; the importer maps
that to the T model of the kernel (`Circuit::transformer`), winding k of transformer `T` is the
element `T.k` (`T` for winding 1). Limits of the import: a switch gate is a plain PWM without dead
time, node names are lower case.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from ..cases import gate_window
from . import Options, ToolResult, run_cmd, timed_repeat_json
from .jouleon import binary, version

NAME = "jouleon"


def handles(case) -> bool:
    return any(e["kind"] in ("transformer", "winding") for e in case.elements())


def _num(x) -> str:
    return repr(float(x))


def _source(w: dict | None, dc) -> str:
    if w is None or w["kind"] == "dc":
        return f"DC {_num(dc if w is None else w['value'])}"
    if w["kind"] == "pulse":
        return (
            f"PULSE({_num(w['v_low'])} {_num(w['v_high'])} {_num(w.get('delay', 0.0))} 0 0 "
            f"{_num(w['width'])} {_num(w['period'])})"
        )
    if w["kind"] == "sine":
        return f"SIN({_num(w.get('offset', 0.0))} {_num(w['amplitude'])} {_num(w['f'])} 0 0 {_num(math.degrees(w.get('phase', 0.0)))})"
    raise ValueError(f"waveform {w['kind']} is not written to the SPICE import")


def netlist(case) -> str:
    lines = [f"jouleon xsim case {case.id}"]
    models = []
    skip = set()
    for e in case.elements():
        name, k = e["name"], e["kind"]
        a, b = e["nodes"]
        if name in skip:
            continue
        if k == "resistor":
            lines.append(f"R_{name} {a} {b} {_num(e['r'])}")
        elif k == "capacitor":
            lines.append(f"C_{name} {a} {b} {_num(e['c'])} IC={_num(e.get('v0', 0.0))}")
        elif k == "inductor":
            lines.append(f"L_{name} {a} {b} {_num(e['l'])} IC={_num(e.get('i0', 0.0))}")
        elif k == "voltage_source":
            lines.append(f"V_{name} {a} {b} {_source(e.get('waveform'), e.get('v'))}")
        elif k == "current_source":
            lines.append(f"I_{name} {a} {b} {_source(e.get('waveform'), e.get('i'))}")
        elif k == "switch":
            g = e["gate"]
            if g.get("t_dead", 0.0) != 0.0:
                raise ValueError(f"{case.id}: the SPICE import has no dead time (switch {name})")
            start, width, period = gate_window(g)
            if start + width <= period * (1.0 + 1e-9):
                pulse = f"PULSE(0 1 {_num(start)} 0 0 {_num(width)} {_num(period)})"
            else:  # on outside the pulse of the off-window
                pulse = f"PULSE(1 0 {_num((start + width) % period)} 0 0 {_num(period - width)} {_num(period)})"
            lines.append(f"VG_{name} g_{name} 0 {pulse}")
            lines.append(f"S_{name} {a} {b} g_{name} 0 SWM_{name}")
            models.append(f".model SWM_{name} SW(RON={_num(e['r_on'])} ROFF={_num(e['r_off'])} VT=0.5 VH=0)")
        elif k == "diode":
            lines.append(f"D_{name} {a} {b} DM_{name}")
            models.append(f".model DM_{name} D(RON={_num(e['r_on'])} ROFF={_num(e['r_off'])} VF={_num(e['v_f0'])})")
        elif k == "transformer":
            # k = 1 mapping of the importer: coupled inductors L_<base>.m<k> = n_k^2 L_m with NT = N_k,
            # in series with the uncoupled leakage inductor (and the winding resistor R_<base>.r<k>),
            # the winding runs from the far end of that chain (dot) to the coupled inductor's n-.
            ws = [e] + [w for w in case.elements() if w["kind"] == "winding" and w["transformer"] == name]
            coupled = []
            for j, w in enumerate(ws, start=1):
                wa, wb = w["nodes"]
                i0 = _num(w.get("i0", 0.0))
                n_k = w["turns"] / e["turns"]
                far = wa
                if w.get("r", 0.0) > 0.0:
                    lines.append(f"R_{name}.r{j} {wa} xr_{name}_{j} {_num(w['r'])}")
                    far = f"xr_{name}_{j}"
                lines.append(f"L_{name}.lk{j} {far} xl_{name}_{j} {_num(w['l_leak'])} IC={i0}")
                lines.append(f"L_{name}.m{j} xl_{name}_{j} {wb} {_num(e['l_m'] * n_k * n_k)} IC={i0} NT={_num(w['turns'])}")
                coupled.append(f"L_{name}.m{j}")
                skip.add(w["name"])
            lines.append(f"K_{name} {' '.join(coupled)} 1")
        else:
            raise ValueError(f"{case.id}: {k} is not written to the SPICE import")
    return "\n".join(lines + models + [".end"]) + "\n"


def _element_names(case) -> dict:
    """Case element name -> element name after the import (winding k of K_x is `K_x.k`)."""
    out = {}
    for e in case.elements():
        if e["kind"] == "transformer":
            out[e["name"]] = e["name"]
            for k, w in enumerate([w for w in case.elements() if w["kind"] == "winding" and w["transformer"] == e["name"]]):
                out[w["name"]] = f"{e['name']}.{k + 2}"
        elif e["kind"] != "winding":
            prefix = {"resistor": "R", "capacitor": "C", "inductor": "L", "voltage_source": "V", "current_source": "I",
                      "switch": "S", "diode": "D"}[e["kind"]]
            out[e["name"]] = f"{prefix}_{e['name']}"
    return out


def options(case, opts: Options) -> dict:
    names = _element_names(case)
    probes = []
    for p in case.probes:
        if p["kind"] == "voltage":
            probes.append({"name": p["name"], "kind": "voltage", "nodes": [n.lower() for n in p["nodes"]]})
        else:
            probes.append({"name": p["name"], "kind": "current", "element": names[p["element"]]})
    return {
        "t_stop": case.t_stop,
        "dt_max": case.dt_max,
        "rel_tol": opts.rel_tol,
        "abs_tol": opts.abs_tol,
        "probes": probes,
        "sample_times": [float(x) for x in case.grid],
    }


def run(case, workdir: Path, opts: Options) -> ToolResult:
    res = ToolResult(NAME, version=version())
    cir = workdir / "net.cir"
    cir.write_text(netlist(case))
    placed, _ = run_cmd([binary(), "schematic", str(cir), "--from-spice", "--json"], workdir, 120)
    sch = workdir / "schematic.jsch.json"
    sch.write_text(json.dumps(json.loads(placed.stdout)["schematic"]))
    inp = workdir / "options.json"
    inp.write_text(json.dumps(options(case, opts)))
    r, wall, solve = timed_repeat_json(
        lambda: run_cmd(
            [binary(), "schematic", str(sch), "--simulate", str(inp), "--json", "--timing"], workdir, opts.timeout
        ),
        opts.repeat,
    )
    (workdir / "output.json").write_text(json.dumps(r))
    for p in case.probes:
        res.samples[p["name"]] = r["samples"][p["name"]]
    res.timings["total_wall_s"] = wall
    # Solver time measured inside the CLI around the tool call (`--timing`, compute_time_s).
    if solve is not None:
        res.timings["solve_s"] = solve
    for k in ("steps_accepted", "steps_rejected", "points"):
        if k in r:
            res.stats[k] = r[k]
    # Linear-solver counters (jouleon-core, K3): factorizations, linear_solves, matrix_dim, nnz_lu.
    res.stats.update(r.get("solver_stats", {}))
    return res
