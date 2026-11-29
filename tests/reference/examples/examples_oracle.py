"""Expected `evaluate_project` results of the example projects in examples/projects/, from the
independent oracles of the reference cases (no Jouleon):

- buck: topology/buck_oracle.py (devices) + the analytic inductor model of
  transient/buck-mode3-inductor-ccm/oracle.py (iGSE triangle, triangle harmonics, Dowell with
  ρ(T), winding temperature fixed point) with the example-ferrite values typed in below;
- half bridge: topology/half_bridge_oracle.py;
- B6: topology/b6-shared-heatsink-tc/oracle.py (library IGBT example-igbt-1200v-100a with its
  temperature coefficients, 25-node thermal network).

Efficiency η = P_out/(P_out + P_loss) with P_out = V_out·I_out (buck, half bridge) and
P_out = (3/2)·(m·V_dc/2)·Î·cos φ (B6, fundamental of sine PWM).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1]
REPO = REF.parents[1]
sys.path[:0] = [str(REF), str(REF / "topology"), str(REF / "losses")]
import buck_oracle  # noqa: E402
import half_bridge_oracle  # noqa: E402

# example-ferrite (jouleon-library builtin_magnetic_materials; illustrative, no datasheet)
EXAMPLE_FERRITE = {"type": "steinmetz", "k": 1.5, "alpha": 1.4, "beta": 2.5}


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REF / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def project_file(name: str) -> dict:
    return json.loads((REPO / "examples" / "projects" / name).read_text(encoding="utf-8"))


def _per_device(p: dict) -> tuple[float, dict]:
    th = p["thermal"]
    assert th["type"] == "per_device"
    r = {d["part"]: d["r_case_ambient"] for d in th["devices"]}
    return th["t_ambient"], r


def _mosfet(part: str, d: dict) -> dict:
    """Tool-shaped device row; mode 1 has no MOSFET recovery loss (reverse_recovery_w = 0)."""
    return {"part": part, "conduction_w": d["conduction_w"], "switching_w": d["switching_w"],
            "reverse_recovery_w": 0.0, "t_j_c": d["t_j_c"]}


def buck(p: dict) -> dict:
    s, op = p["study"], p["study"]["operating_point"]
    t_a, r = _per_device(p)
    lib = {q["id"]: q["library_id"] for q in p["parts"]}
    assert r[s["high_side"]] == r[s["low_side"]]
    dev = buck_oracle.compute({**op, "high_side": lib[s["high_side"]], "low_side": lib[s["low_side"]],
                               "t_ambient": t_a, "r_th_case_ambient": r[s["high_side"]]})
    devices = [_mosfet(s["high_side"], dev["high_side"]), _mosfet(s["low_side"], dev["low_side"])]
    total = dev["total_w"]
    ind_out = None
    if "inductor" in s:
        ind = dict(s["inductor"])
        assert ind["core"] == {"type": "library", "material": "example-ferrite"}
        assert ind["thermal"].get("reference", "ambient") == "ambient"
        ind["core"] = EXAMPLE_FERRITE
        d_i_l = (op["v_in"] - op["v_out"]) * (op["v_out"] / op["v_in"]) / (ind["l"] * op["f_sw"])
        assert abs(d_i_l / op["i_ripple"] - 1) < 1e-12  # l is informational; keep it consistent
        m3 = _load("transient/buck-mode3-inductor-ccm/oracle.py", "m3_oracle")
        inp = {"v_in": op["v_in"], "duty": op["v_out"] / op["v_in"], "f_sw": op["f_sw"], "l": ind["l"],
               "t_ambient": t_a, "load": {"i": op["i_out"]}, "inductor": ind}
        ind_out = m3.compute(inp)["inductor"]
        total += ind_out["p_core_w"] + ind_out["p_winding_w"]
    p_out = op["v_out"] * op["i_out"]
    return {"devices": devices, "inductor": ind_out, "total_loss_w": total,
            "efficiency": p_out / (p_out + total)}


def half_bridge(p: dict) -> dict:
    s, op = p["study"], p["study"]["operating_point"]
    t_a, r = _per_device(p)
    lib = {q["id"]: q["library_id"] for q in p["parts"]}
    assert r[s["high_side"]] == r[s["low_side"]]
    o = half_bridge_oracle.compute({**op, "high_side": lib[s["high_side"]], "low_side": lib[s["low_side"]],
                                    "t_ambient": t_a, "r_th_case_ambient": r[s["high_side"]]})
    p_out = op["v_out"] * op["i_l_avg"]
    return {"devices": [_mosfet(s["high_side"], o["high_side"]), _mosfet(s["low_side"], o["low_side"])],
            "total_loss_w": o["total_w"], "efficiency": p_out / (p_out + o["total_w"])}


def b6(p: dict) -> dict:
    s, op, th = p["study"], p["study"]["operating_point"], p["thermal"]
    assert th["type"] == "shared_heatsink"
    lib = {q["id"]: q["library_id"] for q in p["parts"]}
    mounts = {d["part"]: d for d in th["devices"]}

    def path(ids):
        paths = {(mounts[i]["r_case_sink"], sum(e["r"] for e in mounts[i]["junction_case"]["elements"])) for i in ids}
        assert len(paths) == 1, "the oracle needs one thermal path per device class"
        (r_cs, r_jc), = paths
        return {"r_th_jc": r_jc, "r_th_case_sink": r_cs}

    ids = {lib[i] for i in s["igbts"] + s["diodes"]}
    assert len(ids) == 1
    tc = _load("topology/b6-shared-heatsink-tc/oracle.py", "b6tc_oracle")
    o = tc.compute({**op, "device_id": ids.pop(), "t_ambient": th["t_ambient"],
                    "r_th_sink_ambient": th["r_sink_ambient"],
                    "igbt_thermal": path(s["igbts"]), "diode_thermal": path(s["diodes"])})
    p_out = 1.5 * (op["m"] * op["v_dc"] / 2) * op["i_peak"] * op["cos_phi"]
    devices = [{"part": pid, "conduction_w": d["conduction_w"], "switching_w": d.get("switching_w", 0.0),
                "reverse_recovery_w": d["reverse_recovery_w"], "t_j_c": d["t_j_c"]}
               for pid, d in zip(s["igbts"] + s["diodes"], o["devices"])]
    return {"devices": devices, "t_sink_c": o["t_sink_c"], "total_loss_w": o["total_w"],
            "efficiency": p_out / (p_out + o["total_w"])}


STUDIES = {"buck": buck, "half_bridge": half_bridge, "b6": b6}


def compute(inp: dict) -> dict:
    return STUDIES[inp["project"]["study"]["type"]](inp["project"])
