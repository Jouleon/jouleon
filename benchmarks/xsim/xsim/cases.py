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

SUPPORTED_KINDS = {"resistor", "capacitor", "inductor", "voltage_source", "current_source", "switch"}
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

    def switching_edges(self) -> list:
        """Every gate edge time in [0, t_stop] in s (for solvers that need explicit stop times)."""
        times = set()
        for e in self.elements():
            g = e.get("gate")
            if g is None:
                continue
            period = 1.0 / g["f_sw"]
            k = 0
            while k * period <= self.t_stop:
                for frac in (0.0, g["duty"]):
                    t = k * period + frac * period
                    if t <= self.t_stop:
                        times.add(t)
                k += 1
        return sorted(times)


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
        if e["kind"] == "switch":
            g = e["gate"]
            if g.get("phase", 0.0) != 0.0 or g.get("t_dead", 0.0) != 0.0:
                raise ValueError(f"{case.id}: switch gates with phase or dead time are not translated")
            if not e.get("r_on", 0.0) > 0.0:
                raise ValueError(f"{case.id}: switch {e['name']} needs r_on > 0 (Modelica, ngspice)")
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
        variants.append((raw["id"], raw["circuit"], raw["probes"]))
    elif fam["kind"] == "rc_ladder":
        for n in fam["sizes"]:
            circ, probes = _rc_ladder(n, fam["r"], fam["c"], fam["v"])
            variants.append((f"{raw['id']}-{n}", circ, probes))
    else:
        raise ValueError(f"unknown family {fam['kind']}")
    out = []
    for cid, circ, probes in variants:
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
            reference=raw["reference"],
            tolerance=float(raw["tolerance"]),
            size=len(circ["elements"]),
            checks=raw.get("checks", []),
        )
        _validate(case)
        out.append(case)
    return out


def load_all(directory: Path, only: list[str] | None = None) -> list[Case]:
    cases = []
    for p in sorted(directory.glob("*.json")):
        for c in load(p):
            if not only or any(c.id == o or c.id.startswith(o + "-") for o in only):
                cases.append(c)
    return cases
