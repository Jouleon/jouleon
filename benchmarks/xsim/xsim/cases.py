"""Load benchmark cases and expand case families (scaling benchmarks).

A case is one netlist in the input schema of the Jouleon tool `transient_simulate` (the single
source of truth); every other simulator gets a translation of the same netlist. All values are
SI units (V, A, Ohm, H, F, s, Hz).
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SUPPORTED_KINDS = {
    "resistor", "capacitor", "inductor", "voltage_source", "current_source", "switch", "diode", "igbt",
    "transformer", "winding",
}
# Elements with a PWM gate (f_sw, duty, phase, t_dead, complementary).
GATED_KINDS = {"switch", "igbt"}
SUPPORTED_WAVEFORMS = {"dc", "step", "pulse", "sine"}


@dataclass
class Case:
    id: str
    description: str
    purpose: str
    circuit: dict
    initial_state: str
    t_stop: float
    dt_max: float
    grid: np.ndarray
    probes: list
    reference: dict
    tolerance: float
    size: int = field(default=0)  # number of elements, for the scaling tables
    heavy: bool = False  # only run when named explicitly (or with --heavy): minutes or more per tool
    checks: list = field(default_factory=list)  # explicit expected values (closed form), see README

    def elements(self) -> list:
        return self.circuit["elements"]

    def element(self, name: str) -> dict:
        for e in self.elements():
            if e["name"] == name:
                return e
        raise KeyError(name)

    def nodes(self) -> list:
        seen = []
        for e in self.elements():
            for n in e["nodes"]:
                if n != "0" and n not in seen:
                    seen.append(n)
        return seen

    def transformers(self) -> list:
        """[(winding-1 element, [winding elements 2..W])] in netlist order."""
        out = []
        for e in self.elements():
            if e["kind"] == "transformer":
                out.append((e, [w for w in self.elements() if w["kind"] == "winding" and w["transformer"] == e["name"]]))
        return out

    def switching_edges(self) -> list:
        """Every gate edge time in [0, t_stop] in s (for solvers that need explicit stop times)."""
        times = set()
        for e in self.elements():
            if e["kind"] in GATED_KINDS:
                times.update(gate_edges(e["gate"], self.t_stop))
        return sorted(times)


def gate_window(g: dict) -> tuple[float, float, float]:
    """(start, width, period) in s of the on-window of a PWM gate, start in [0, period).

    Same definition as the kernel (`Pwm::is_on`, jouleon-core): the period starts at phase*T; the
    gate is on in [phase*T + t_dead, phase*T + duty*T); complementary: in
    [phase*T + duty*T + t_dead, phase*T + T). The signal is periodic and also defined before its
    first period start (t >= 0), so a window can wrap around t = k*T (start + width > period).
    """
    period = 1.0 / g["f_sw"]
    phase, t_dead, duty = g.get("phase", 0.0), g.get("t_dead", 0.0), g["duty"]
    if g.get("complementary", False):
        a, b = phase * period + duty * period + t_dead, phase * period + period
    else:
        a, b = phase * period + t_dead, phase * period + duty * period
    return a % period, b - a, period


def gate_edges(g: dict, t_stop: float) -> list:
    """Turn-on and turn-off times of the gate in (0, t_stop], in s."""
    start, width, period = gate_window(g)
    out = []
    k = -1
    while start + k * period <= t_stop:
        for t in (start + k * period, start + k * period + width):
            if 0.0 < t <= t_stop:
                out.append(t)
        k += 1
    return sorted(set(out))


def _validate(case: Case) -> None:
    if case.initial_state != "element_ic":
        raise ValueError(f"{case.id}: only initial_state element_ic is translated")
    names = set()
    for e in case.elements():
        if e["kind"] not in SUPPORTED_KINDS:
            raise ValueError(f"{case.id}: element kind {e['kind']} has no translation yet")
        if e["name"] in names:
            raise ValueError(f"{case.id}: duplicate element name {e['name']}")
        names.add(e["name"])
        w = e.get("waveform")
        if w is not None and w["kind"] not in SUPPORTED_WAVEFORMS:
            raise ValueError(f"{case.id}: waveform {w['kind']} has no translation yet")
        if e["kind"] in GATED_KINDS | {"diode"}:
            # The ngspice B source divides by r_on, the Modelica switch and diode need Ron >= 0; the
            # translators use r_on > 0 so that every tool sees the same piecewise linear device.
            if not e.get("r_on", 0.0) > 0.0:
                raise ValueError(f"{case.id}: {e['kind']} {e['name']} needs r_on > 0 (Modelica, ngspice)")
        if e["kind"] in GATED_KINDS:
            g = e["gate"]
            start, width, period = gate_window(g)
            if not 0.0 < width < period:
                raise ValueError(f"{case.id}: gate of {e['name']} has no on-window (width {width} s)")
            td = g.get("t_dead", 0.0)
            if not (td == 0.0 or td >= 1e-6 * period):
                raise ValueError(f"{case.id}: t_dead of {e['name']} must be 0 or >= 1e-6 T")
        if e["kind"] == "winding":
            tr = [x for x in case.elements() if x["kind"] == "transformer" and x["name"] == e.get("transformer")]
            if not tr or case.elements().index(tr[0]) > case.elements().index(e):
                raise ValueError(f"{case.id}: winding {e['name']} needs an earlier transformer element it names")
    for tr, wd in case.transformers():
        if not 1 <= len(wd) <= 3:
            raise ValueError(f"{case.id}: transformer {tr['name']} has {len(wd) + 1} windings, needs 2 to 4")
    for p in case.probes:
        if p["kind"] == "current" and p["element"] not in names:
            raise ValueError(f"{case.id}: probe {p['name']} names unknown element")


def _rc_ladder(n: int, r: float, c: float, v: float) -> tuple[dict, list]:
    els = [{"kind": "voltage_source", "name": "V1", "nodes": ["n0", "0"], "v": v}]
    for k in range(1, n + 1):
        els.append({"kind": "resistor", "name": f"R{k}", "nodes": [f"n{k-1}", f"n{k}"], "r": r})
        els.append({"kind": "capacitor", "name": f"C{k}", "nodes": [f"n{k}", "0"], "c": c, "v0": 0.0})
    # The step diffuses about sqrt(t / RC) sections into the ladder; with the default 1000 RC time
    # constants the far end stays at ~0 V, so the probes sit where the signal is.
    probe_nodes = sorted({k for k in (1, 5, 10) if k <= n})
    probes = [{"name": f"v_{k}", "kind": "voltage", "nodes": [f"n{k}", "0"]} for k in probe_nodes]
    return {"elements": els}, probes


def load(path: Path) -> list[Case]:
    raw = json.loads(path.read_text())
    variants = []
    fam = raw.get("family")
    if fam is None:
        variants.append((raw["id"], raw["circuit"], raw["probes"], False, raw["reference"]))
    elif fam["kind"] == "rc_ladder":
        heavy = set(fam.get("heavy_sizes", []))
        for n in list(fam["sizes"]) + sorted(heavy - set(fam["sizes"])):
            circ, probes = _rc_ladder(n, fam["r"], fam["c"], fam["v"])
            ref = copy.deepcopy(raw["reference"])
            if ref.get("model") == "rc_ladder":
                ref["params"] = {**ref["params"], "n": n}
            variants.append((f"{raw['id']}-{n}", circ, probes, n in heavy, ref))
    else:
        raise ValueError(f"unknown family {fam['kind']}")
    out = []
    for cid, circ, probes, heavy, reference in variants:
        case = Case(
            id=cid,
            description=raw["description"],
            purpose=raw.get("purpose", "accuracy"),
            circuit=copy.deepcopy(circ),
            initial_state=raw.get("initial_state", "element_ic"),
            t_stop=float(raw["t_stop"]),
            dt_max=float(raw["dt_max"]),
            grid=np.linspace(0.0, float(raw["t_stop"]), int(raw["grid_points"])),
            probes=probes,
            reference=reference,
            heavy=heavy,
            tolerance=float(raw["tolerance"]),
            size=len(circ["elements"]),
            checks=raw.get("checks", []),
        )
        _validate(case)
        out.append(case)
    return out


def load_all(directory: Path, only: list[str] | None = None, include_heavy: bool = False) -> list[Case]:
    """Cases of every file in `directory`. `only` selects by id or family id (`rc-ladder`); heavy
    cases (marked in the family as `heavy_sizes`) are left out unless `include_heavy` or their
    exact id is in `only`."""
    cases = []
    for p in sorted(directory.glob("*.json")):
        for c in load(p):
            named = bool(only) and c.id in only
            if only and not (named or any(c.id.startswith(o + "-") for o in only)):
                continue
            if c.heavy and not (include_heavy or named):
                continue
            cases.append(c)
    return cases
