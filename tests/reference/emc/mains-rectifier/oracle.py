#!/usr/bin/env python3
"""Mains current of a bridge rectifier with a capacitor: harmonics, THD and power.

Own integration, no Jouleon code. States: line current i and capacitor voltage v_c. While a pair of
diodes conducts (s = +1 or -1, diode = 0.8 V + 30 mOhm):

    L di/dt   = v - R1 i - s (2 V_F + v_c) - 2 r_on i
    C dv_c/dt = |i| - v_c / R2

The current ends at its zero crossing and starts again when |v| exceeds v_c + 2 V_F. Classical
Runge-Kutta with 1 us, both events by linear interpolation. The harmonics are Fourier integrals of
the last two periods (straight lines between the steps), and P = mean(v i).

Tolerance 0.3 %: the circuit has 1 MOhm in the blocked diodes, which adds up to 0.05 %, and the adaptive
steps of Jouleon give the ends of the short current pulses to about 0.1 %.

    python3 oracle.py          print the values
    python3 oracle.py --write  write them into case.json
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).parent
PROJECT = HERE.parents[3] / "examples/projects/mains-rectifier.jouleon"

V_PK, F = 325.27, 50.0
R1, L1 = 0.5, 1e-3
V_F, R_ON = 0.8, 0.03
C1, V_C0, R2 = 220e-6, 300.0, 300.0
T_STOP, H = 0.2, 1e-6
W = 2.0 * math.pi * F


def simulate():
    """Line current at every step."""
    v = lambda t: V_PK * math.sin(W * t)
    i, vc, s = 0.0, V_C0, 0
    current = [0.0]
    r = R1 + 2.0 * R_ON

    def slope(t, i, vc):
        if s == 0:
            return 0.0, -vc / R2 / C1
        return (v(t) - r * i - s * (2.0 * V_F + vc)) / L1, (s * i - vc / R2) / C1

    n = round(T_STOP / H)
    for k in range(n):
        t = k * H
        if s == 0 and abs(v(t)) > vc + 2.0 * V_F:
            s = 1 if v(t) > 0 else -1
        a1, b1 = slope(t, i, vc)
        a2, b2 = slope(t + H / 2, i + H / 2 * a1, vc + H / 2 * b1)
        a3, b3 = slope(t + H / 2, i + H / 2 * a2, vc + H / 2 * b2)
        a4, b4 = slope(t + H, i + H * a3, vc + H * b3)
        i += H / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        vc += H / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        if s != 0 and s * i <= 0.0:
            i, s = 0.0, 0
        current.append(i)
    return current


def evaluate(current):
    per = round(1.0 / F / H)
    n = 2 * per
    x = current[-n - 1 :]
    first = len(current) - 1 - n
    # Trapezoidal rule over whole periods; the step is 1/20000 of a period.
    c = {}
    for h in range(1, 41):
        re = im = 0.0
        for k in range(n):
            p = 2.0 * math.pi * ((h * (first + k)) % per) / per
            re += x[k] * math.cos(p)
            im += x[k] * math.sin(p)
        c[h] = (2.0 * re / n, 2.0 * im / n)
    rms = math.sqrt(sum(a * a for a in x[:-1]) / n)
    i_h = {h: math.hypot(*c[h]) / math.sqrt(2.0) for h in c}
    v_rms = V_PK / math.sqrt(2.0)
    p = v_rms * c[1][1] / math.sqrt(2.0)
    distortion = math.sqrt(sum(i_h[h] ** 2 for h in range(2, 41)))
    return {
        "i_h": i_h,
        "rms": rms,
        "p": p,
        "s": v_rms * rms,
        # Positive for a lagging current: i = b sin(wt) + a cos(wt) lags for a < 0.
        "q_1": -v_rms * c[1][0] / math.sqrt(2.0),
        "power_factor": p / (v_rms * rms),
        "cos_phi_1": p / (v_rms * i_h[1]),
        "thd_f": distortion / i_h[1],
    }


def main():
    r = evaluate(simulate())
    p = r["p"]
    table = {3: 3.4, 5: 1.9, 7: 1.0, 9: 0.5, 11: 0.35}  # class D, mA per watt
    expected = [
        ("/phases/0/power/p", p),
        ("/phases/0/power/s", r["s"]),
        ("/phases/0/power/q_1", r["q_1"]),
        ("/phases/0/power/power_factor", r["power_factor"]),
        ("/phases/0/power/cos_phi_1", r["cos_phi_1"]),
        ("/phases/0/current/rms", r["rms"]),
        ("/phases/0/current/thd_f", r["thd_f"]),
        ("/phases/0/current/harmonics/0", r["i_h"][1]),
    ]
    for h, per_watt in table.items():
        at = f"/phases/0/comparison/orders/{h - 2}"
        expected += [
            (f"{at}/order", h),
            (f"{at}/current", r["i_h"][h]),
            (f"{at}/limit", per_watt * 1e-3 * p),
            (f"{at}/margin", per_watt * 1e-3 * p - r["i_h"][h]),
        ]
    for path, value in expected:
        print(f"{path:45} {value:.6g}")
    if "--write" in sys.argv:
        case = {
            "id": "emc/mains-rectifier",
            "description": "Mains current of a 230 V, 50 Hz bridge rectifier with 220 uF and 1 mH at "
            "340 W: power, power factor, cos phi, THD and the harmonics 3 to 11 next to the limits "
            "of IEC 61000-3-2 class D.",
            "source": "numerical: own Runge-Kutta integration, tests/reference/emc/mains-rectifier/oracle.py",
            "status": "active",
            "tool": "signal_analysis",
            "input": {
                "project": json.loads(PROJECT.read_text()),
                "phases": [{"v": "V(ac)", "i": "I(L1)"}],
                "limit": "iec61000-3-2-class-d",
            },
            "expected": [
                {"path": a, "value": b, "rel_tol": 1e-9}
                if a.endswith("/order")
                else {"path": a, "value": float(f"{b:.7g}"), "rel_tol": 3e-3}
                for a, b in expected
            ],
        }
        (HERE / "case.json").write_text(json.dumps(case, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
