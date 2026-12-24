#!/usr/bin/env python3
"""Independent check of the controller design (jouleon-core, circuit::control_design).

The core uses the closed small-signal model of Maksimovic and Zane (2007). This script does not:
it integrates the switched converter over one sampling period with matrix exponentials,
linearises that map with central differences, builds the state matrix of the closed loop
including the controller and the delay, and reads

* the stability from its eigenvalues,
* the gain margin from the factor on the gains at which the largest eigenvalue reaches 1,
* crossover, phase margin and sensitivity from a dense frequency sweep of the open loop,
* the load-step response from the iterated closed-loop map.

Needs numpy and scipy. Prints the values that tests/control_design.rs of jouleon-core uses and
checks the reference cases tests/reference/control/.
"""

import json
import os
import sys
from pathlib import Path

# The matrices are tiny: threads in the linear algebra library only cost time.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq


def period_map(p, i_out_r, x, d, i_step):
    """State (i_L, v_C) after one PWM period with duty d, load resistor and extra load current."""
    r_load = p["v_out"] / i_out_r if i_out_r > 0 else np.inf
    g = 1 / r_load if np.isfinite(r_load) else 0.0
    t = 1 / p["f_sw"]

    def rhs_matrices(on):
        # Unknown v_out from the node equation, solved here by evaluating the circuit at unit
        # vectors, so that no hand-made matrix enters.
        def f(il, vc, vin, istep):
            connected = 1.0 if p["kind"] == "buck" or not on else 0.0
            source = vin if p["kind"] == "boost" or on else 0.0
            ix = connected * il
            # v = vc + esr*(ix - g*v - istep)
            v = (vc + p["r_esr"] * (ix - istep)) / (1 + p["r_esr"] * g)
            ic = ix - g * v - istep
            return np.array([(source - p["r_l"] * il - connected * v) / p["l"], ic / p["c"]]), v

        cols = [f(*e)[0] for e in np.eye(4)]
        out = [f(*e)[1] for e in np.eye(4)]
        m = np.zeros((4, 4))
        m[:2, :] = np.array(cols).T
        return m, np.array(out)

    m_on, _ = rhs_matrices(True)
    m_off, v_off = rhs_matrices(False)
    z = np.array([x[0], x[1], p["v_in"], i_step])
    z = expm(m_off * (1 - d) * t) @ (expm(m_on * d * t) @ z)
    return z[:2], v_off @ z


def operating_point(p, i_out):
    """Duty cycle as the core defines it (average balance) and the periodic state."""
    drop = p["r_l"] * i_out
    if p["kind"] == "buck":
        d = (p["v_out"] + drop) / p["v_in"]
    else:
        roots = np.roots([p["v_out"], -p["v_in"], drop])
        d = 1 - max(roots.real)
    f0, _ = period_map(p, i_out, np.zeros(2), d, 0.0)
    jac = np.array([period_map(p, i_out, e, d, 0.0)[0] - f0 for e in np.eye(2)]).T
    return d, np.linalg.solve(np.eye(2) - jac, f0)


def linearise(p, i_out):
    d, x0 = operating_point(p, i_out)
    h = np.array([1e-3, 1e-3])
    a = np.zeros((2, 2))
    for j in range(2):
        e = np.zeros(2)
        e[j] = h[j]
        (xp, _), (xm, _) = (period_map(p, i_out, x0 + s * e, d, 0.0) for s in (1, -1))
        a[:, j] = (xp - xm) / (2 * h[j])
    hd = 1e-6
    b = (period_map(p, i_out, x0, d + hd, 0.0)[0] - period_map(p, i_out, x0, d - hd, 0.0)[0]) / (2 * hd)
    # Output at the sampling instant as a function of the state there (off-interval) and of the
    # load step: v = k*(vc + esr*(iL - i)).
    k = 1 / (1 + p["r_esr"] * i_out / p["v_out"])
    c = np.array([k * p["r_esr"], k])
    r = -k * p["r_esr"]
    w = period_map(p, i_out, x0, d, 0.5)[0] - period_map(p, i_out, x0, d, -0.5)[0]
    return a, b, c, w, r


def closed_loop(p, i_out, gains, factor=1.0):
    """x[k+1] = M x[k] + w*i, one row per sample; n periods per sample, q periods of delay."""
    a, b, c, w, r = linearise(p, i_out)
    kp, ki, kd, tf = gains
    kp, ki, kd = kp * factor, ki * factor, kd * factor
    n, q = p["n"], p["q"]
    ts = n / p["f_sw"]
    # State: iL, vC, integral, slope, v_last, and the duty of the last q periods (register pipe).
    size = 5 + q + 1
    m = np.zeros((size, size))
    offset = np.zeros(size)

    def step(s, load):
        s = s.copy()
        v = c @ s[:2] + r * load
        integral = s[2] - ki * ts * v
        slope = s[3] + ((v - s[4]) / ts - s[3]) * ts / (tf + ts)
        duty = integral - kp * v - kd * slope
        # pipe[j] = duty that the period j after this sample uses (without this sample).
        pipe = list(s[5:])
        x = s[:2]
        used = pipe[:q] + [duty] * (n + 1)
        for j in range(n):
            x = a @ x + b * used[j] + w * load
        rest = used[n:]
        # After this sample the register holds `duty` for all later periods.
        rest = rest[:q] + [duty]
        while len(rest) < q + 1:
            rest.insert(-1, duty)
        return np.concatenate([x, [integral, slope, v], rest[: q + 1]]), v

    base, _ = step(np.zeros(size), 0.0)
    for j in range(size):
        e = np.zeros(size)
        e[j] = 1.0
        m[:, j] = step(e, 0.0)[0] - base
    offset = step(np.zeros(size), 1.0)[0]
    return m, offset, step, (a, b, c, w, r)


def figures(p, i_out, gains):
    m, _, step, (a, b, c, _, _) = closed_loop(p, i_out, gains)
    rho = max(abs(np.linalg.eigvals(m)))
    radius = lambda k: max(abs(np.linalg.eigvals(closed_loop(p, i_out, gains, k)[0]))) - 1

    kp, ki, kd, tf = gains
    n, q = p["n"], p["q"]
    ts = n / p["f_sw"]
    an = np.linalg.matrix_power(a, n)

    def loop(f):
        z = np.exp(2j * np.pi * f * ts)
        # Duty of sample k acts in the periods q, q+1, ... after it until the next one's does.
        drive = np.zeros(2, complex)
        for j in range(n):
            k = (j - q) // n  # sample whose duty period j uses, relative to this one
            drive += np.linalg.matrix_power(a, n - 1 - j) @ b * z**k
        plant = c @ np.linalg.solve(z * np.eye(2) - an, drive)
        al = ts / (tf + ts)
        slope = al * (1 - 1 / z) / ts / (1 - (1 - al) / z)
        return plant * (kp + ki * ts / (1 - 1 / z) + kd * slope)

    fs = np.geomspace(1.0, 0.5 / ts, 200_001)
    # The sweep is a rational function of z: use its values on the dense grid.
    ls = np.array([loop(f) for f in fs[::20]])
    grid = fs[::20]
    cross = [i for i in range(len(grid) - 1) if (abs(ls[i]) > 1) != (abs(ls[i + 1]) > 1)]
    f_c = [brentq(lambda f: abs(loop(f)) - 1, grid[i], grid[i + 1], xtol=1e-9) for i in cross]
    pm = min(abs(np.degrees(np.angle(-loop(f)))) for f in f_c)
    i = int(np.argmax(1 / abs(1 + ls)))
    fine = np.linspace(grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)], 2001)
    ms = max(1 / abs(1 + loop(f)) for f in fine)
    # Gain margin: first factor above 1 with an eigenvalue on the unit circle.
    ks = np.geomspace(1.0, 1e3, 600)
    gm = None
    for lo, hi in zip(ks, ks[1:]):
        if radius(hi) > 0:
            gm = brentq(radius, lo, hi, xtol=1e-10)
            break
    s = np.zeros(m.shape[0])
    vs = [0.0]
    s, _ = step(s, 0.0)
    # The load steps right after sample 0, whose output the controller has already read.
    first = np.zeros(m.shape[0])
    x = first[:2]
    for _ in range(n):
        x = a @ x + closed_loop(p, i_out, gains)[3][3]
    first[:2] = x
    s = first
    for _ in range(20000):
        s, v = step(s, 1.0)
        vs.append(v)
    vs = np.abs(vs)
    peak = vs.max()
    last = int(np.nonzero(vs > 0.1 * peak)[0][-1])
    return dict(rho=rho, f_c=max(f_c), pm=pm, gm=gm, ms=ms, dev=peak, t_rec=(last + 1) * ts)


CASES = {
    "buck_pid": (
        dict(kind="buck", v_in=48.0, v_out=12.0, l=4.7e-6, c=200e-6, r_l=5e-3, r_esr=2e-3, f_sw=200e3, n=1, q=1),
        20.0,
        (4e-3, 300.0, 6e-7, 2.5e-6),
    ),
    "buck_pi_light_load": (
        dict(kind="buck", v_in=48.0, v_out=12.0, l=4.7e-6, c=200e-6, r_l=5e-3, r_esr=2e-3, f_sw=200e3, n=1, q=1),
        10.0,
        (1e-3, 40.0, 0.0, 0.0),
    ),
    "buck_two_periods": (
        dict(kind="buck", v_in=12.0, v_out=3.3, l=2.2e-6, c=44e-6, r_l=15e-3, r_esr=3e-3, f_sw=500e3, n=2, q=3),
        5.0,
        (5e-3, 900.0, 3e-7, 2e-6),
    ),
    "boost_pid": (
        dict(kind="boost", v_in=24.0, v_out=48.0, l=22e-6, c=220e-6, r_l=10e-3, r_esr=10e-3, f_sw=100e3, n=1, q=1),
        5.0,
        (6e-3, 50.0, 2e-6, 5e-6),
    ),
    "boost_no_delay": (
        dict(kind="boost", v_in=200.0, v_out=400.0, l=300e-6, c=470e-6, r_l=50e-3, r_esr=30e-3, f_sw=50e3, n=1, q=0),
        10.0,
        (7e-3, 14.0, 5e-6, 1e-5),
    ),
}


# Figures of the oracle by their path in the result of the tool controller_design.
PATHS = {
    "f_c": "f_crossover_hz",
    "pm": "phase_margin_deg",
    "gm": "gain_margin",
    "ms": "m_s",
    "dev": "deviation_v_per_a",
    "t_rec": "t_recovery_s",
}


def check(name, d, f):
    """Compares the reference case tests/reference/control/<name>, if there is one."""
    path = Path(__file__).resolve().parents[1] / "reference" / "control" / name / "case.json"
    if not path.exists():
        return 0
    case = json.loads(path.read_text())
    want = {"/duty": d}
    want.update({f"/full_load/{key}": f[k] for k, key in PATHS.items()})
    wrong = 0
    for e in case["expected"]:
        value = want.pop(e["path"])
        if abs(value - e["value"]) > e["rel_tol"] * abs(value):
            print(f"  {name}{e['path']}: case {e['value']}, oracle {value}")
            wrong += 1
    if want:
        print(f"  {name}: not in the case: {sorted(want)}")
    return wrong + len(want)


def main():
    wrong = 0
    for name, (p, i_out, gains) in CASES.items():
        d, _ = operating_point(p, i_out)
        f = figures(p, i_out, gains)
        print(name, f"d={d:.9f}", *(f"{k}={v:.7g}" for k, v in f.items()))
        wrong += check(name.replace("_", "-"), d, f)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
