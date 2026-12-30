#!/usr/bin/env python3
"""Oracle for the turn-on energy that fits the freewheeling device (jouleon/jouleon#466).

Cases: ``topology/boost-schottky-turn-on``, ``boost-schottky-turn-on-missing``,
``boost-schottky-turn-on-time-domain``, ``buck-gan-turn-on``.

The inductor current of one period is integrated on a time grid from the voltage across the inductor; the switching
edges are found as the jumps of the sampled current of the switch, and the device that carried the current before a
turn-on as the one whose sampled current ends there. Its kind selects the energy of the datasheet. The closed forms
of the READMEs are not used. NumPy only, never imports Jouleon.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import check_cases, load_case  # noqa: E402

N = 1_000_000  # samples per period


def table(dev: dict) -> dict[str, tuple[float, float]]:
    """(E_on in J at 25 °C, coefficient in 1/K) for each kind of freewheeling device."""
    data = dev["freewheel"]
    kinds = ["with_recovery", "without_recovery"]
    measured = data["e_on_diode"]
    known = (dev["e_on_ref"], dev.get("e_on_tc", 0.0))
    # Without a second measurement the stated energy counts for both kinds.
    other = data.get("e_on_other")
    second = (other["e_ref"], other.get("tc", 0.0)) if other else known
    return {measured: known, kinds[1 - kinds.index(measured)]: second}


def kind(partner: dict) -> str:
    """Kind of a diode (`recovery`) or of a transistor (`freewheel.recovery_free`)."""
    if "recovery" in partner:
        return partner["recovery"]
    return "without_recovery" if partner["freewheel"].get("recovery_free") else "with_recovery"


def period(v_on: float, v_off: float, i_mean: float, ripple: float) -> tuple[np.ndarray, np.ndarray]:
    """Gate signal and inductor current of one period, for the inductor voltages of the two intervals in V."""
    duty = -v_off / (v_on - v_off)
    on = (np.arange(N) + 0.5) / N < duty
    slope = np.where(on, v_on, v_off)
    i = np.concatenate([[0.0], np.cumsum(slope)[:-1]])
    i *= ripple / np.ptp(np.append(i, i[-1] + slope[-1]))
    return on, i - np.mean(i) + i_mean


def switching(dev: dict, partner: dict, v: float, on: np.ndarray, i_l: np.ndarray, f_sw: float, t_j: float) -> dict:
    """Edges of the switch against the voltage `v` in V; its partner conducts while it is off."""
    i_s, i_p = np.where(on, i_l, 0.0), np.where(on, 0.0, i_l)
    k_on = int(np.flatnonzero(on & ~np.roll(on, 1))[0])
    k_off = int(np.flatnonzero(~on & np.roll(on, 1))[0])
    assert i_p[k_on - 1] > 0.0 and i_p[k_on] == 0.0, "the partner hands the current over"
    i_on, i_off = i_s[k_on], i_s[k_off - 1]
    e_ref, tc = table(dev)[kind(partner)]
    scale = v / dev["v_ref"] / dev["i_ref"]
    e_on = e_ref * i_on * scale * (1 + tc * (t_j - 25.0))
    e_off = dev["e_off_ref"] * i_off * scale * (1 + dev.get("e_off_tc", 0.0) * (t_j - 25.0))
    return {"i_on_a": i_on, "i_off_a": i_off, "switching_w": (e_on + e_off) * f_sw,
            "conduction_w": dev["r_ds_on_25"] * np.mean(i_s**2)}


def boost(inp: dict) -> dict:
    v_in, v_out = inp["v_in"], inp["v_out"]
    # Without losses the input current is P/V_in.
    on, i_l = period(v_in, v_in - v_out, inp["i_out"] * v_out / v_in, inp["i_ripple"])
    s = switching(inp["low_side_device"], inp["high_side_diode"], v_out, on, i_l, inp["f_sw"], inp["t_j"])
    return {"low_side": s, "high_side": {"switching_w": 0.0},
            "losses": {"devices": [{"switching_w": 0.0}, {"switching_w": s["switching_w"]}]}}


def buck(inp: dict) -> dict:
    assert inp["device"]["r_ds_on_tc"] == 0.0 and "e_on_tc" not in inp["device"], "no loss depends on T_j"
    on, i_l = period(inp["v_in"] - inp["v_out"], -inp["v_out"], inp["i_out"], inp["i_ripple"])
    s = switching(inp["device"], inp["device"], inp["v_in"], on, i_l, inp["f_sw"], 25.0)
    return {"high_side": s, "low_side": {"switching_w": 0.0}}


def main() -> int:
    cases = {"boost-schottky-turn-on": boost, "boost-schottky-turn-on-missing": boost,
             "boost-schottky-turn-on-time-domain": boost, "buck-gan-turn-on": buck}
    results = {f"topology/{k}": m(load_case(f"topology/{k}")["input"]) for k, m in cases.items()}
    # Samples lie half a step next to the edges.
    return check_cases(results, 1e-5, 1e-12)


if __name__ == "__main__":
    sys.exit(main())
