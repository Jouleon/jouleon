#!/usr/bin/env python3
"""Oracle for the transformer reference cases (V23-VER-02, #239; element V23-CORE-01, #232).

Cases (tool ``schematic_simulate``, transformer symbol of the schematic editor):

- ``transformer/step-resistive-load``: 10 V DC switched onto winding 1 at t = 0, winding 2
  loaded with R2, all winding currents 0 at t = 0;
- ``transformer/sine-steady-state``: 10 V, 50 kHz sine on winding 1, winding 2 loaded with R2,
  the initial winding currents set to the sinusoidal steady state (phasors), so the response is
  periodic from t = 0;
- ``transformer/centre-tap-sine``: three windings, windings 2 and 3 a centre-tapped secondary
  (tap = b2 = a3, grounded) with one load per half, sinusoidal steady state as above.

Model, restated from the literature (coupled-inductor T model with explicit leakage and the
magnetizing inductance referred to winding 1; Erickson & Maksimović, *Fundamentals of Power
Electronics*, 3rd ed., ch. "Basic Magnetics Theory"): n_k = N_k/N_1, magnetizing current
i_m = Σ n_j·i_j, winding voltage v_k = R_k·i_k + L_σk·di_k/dt + n_k·L_m·di_m/dt, i.e.
v = R_w·i + L·di/dt with L = L_m·n·nᵀ + diag(L_σ). Winding currents flow from the dotted pin a_k
through the winding to b_k. Each case drives winding 1 directly from the source (a1 = plus) and
closes every other winding k over its own load R_Lk between a_k and b_k, so
v_1 = v_src(t), v_k = −R_Lk·i_k (k ≥ 2), and

    L·di/dt = u(t) − (R_w + R_L)·i,   u = (v_src, 0, …).

Routes: (1) step: eigen-decomposition of A = −L⁻¹·R and the exact affine solution; sine:
complex phasors I = (R + jωL)⁻¹·U; (2) independent check by RK4 time integration from the
initial state (and, for the step, the matrix exponential of the augmented system). The
case tolerances are justified by (3): the trapezoidal rule at the case's dt_max with linear
interpolation at the sample times (the solver's method; Jouleon never runs here), whose
deviation from the exact value must stay below a tenth of the case tolerance.
NumPy and the standard library only; never imports Jouleon.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, expm, load_case  # noqa: E402

# The case values were written from route 1 of this oracle; the comparison guards against drift
# between case.json and the derivation: agreement to rounding.
REL, ABS = 1e-9, 1e-12
CASES = (
    "transformer/step-resistive-load",
    "transformer/sine-steady-state",
    "transformer/centre-tap-sine",
)


def symbol(inp: dict, name: str) -> dict:
    for s in inp["schematic"]["symbols"]:
        if s.get("name") == name:
            return s
    raise KeyError(name)


def model(inp: dict):
    """L (H), total series resistance per winding (Ω), source description from the schematic."""
    t = symbol(inp, "T1")
    assert t["kind"] == "transformer"
    p = t["params"]
    ws = p["windings"]
    n = np.array([w["turns"] / ws[0]["turns"] for w in ws])
    lmat = p["l_m"] * np.outer(n, n) + np.diag([w["l_leak"] for w in ws])
    r = np.array([w.get("r", 0.0) for w in ws])
    loads = np.zeros(len(ws))
    for k in range(1, len(ws)):
        rl = symbol(inp, f"R{k + 1}")
        assert rl["kind"] == "resistor"
        loads[k] = rl["params"]["r"]
    i0 = np.array([w.get("i0", 0.0) for w in ws])
    wave = symbol(inp, "V1")["params"]["waveform"]
    return lmat, r + loads, loads, i0, wave, n


def source(wave: dict):
    """v_src(t) in V for the core waveform variants used here."""
    if "Dc" in wave:
        v = wave["Dc"]["value"]
        return lambda t: v
    s = wave["Sine"]
    return lambda t: s["offset"] + s["amplitude"] * math.sin(2 * math.pi * s["f"] * t + s["phase"])


def probes(inp: dict, loads: np.ndarray):
    """Probe name → function of the winding currents; checks the case's probe definitions."""
    out = {}
    for p in inp["probes"]:
        if p["kind"] == "current":
            el = p["element"]
            k = 0 if el == "T1" else int(el.split(".")[1]) - 1
            out[p["name"]] = lambda i, k=k: i[..., k]
        else:
            # Voltage across the load of winding k, measured a_k − b_k: v_k = −R_Lk·i_k.
            k = int(p["name"].split("_")[1]) - 1
            assert p["nodes"] == VOLTAGE_NODES[inp["schematic"]["title"]][p["name"]], p
            out[p["name"]] = lambda i, k=k: -loads[k] * i[..., k]
    return out


# Node pairs (a_k, b_k) of the secondary windings in the three schematics (the oracle checks
# that the case measures exactly these).
VOLTAGE_NODES = {
    "Transformer step, resistive load": {"v_2": ["out_p", "out_n"]},
    "Transformer sine steady state, resistive load": {"v_2": ["out_p", "out_n"]},
    "Transformer centre-tapped secondary, sine steady state": {"v_2": ["top", "0"], "v_3": ["0", "bot"]},
}


def exact_step(lmat, rtot, v_dc, i0, t):
    """Route 1: x(t) = x_ss + P·e^{Λt}·P⁻¹·(x0 − x_ss), A = −L⁻¹R, x_ss = R⁻¹u."""
    a = -np.linalg.solve(lmat, np.diag(rtot))
    u = np.zeros(len(rtot))
    u[0] = v_dc
    x_ss = u / rtot
    lam, p = np.linalg.eig(a)
    c = np.linalg.solve(p, i0 - x_ss)
    return np.array([np.real(x_ss + p @ (np.exp(lam * tk) * c)) for tk in t])


def expm_step(lmat, rtot, v_dc, i0, t):
    """Route 2a: exponential of the augmented matrix [[A, b], [0, 0]]."""
    m = len(rtot)
    a = -np.linalg.solve(lmat, np.diag(rtot))
    u = np.zeros(m)
    u[0] = v_dc
    aug = np.zeros((m + 1, m + 1))
    aug[:m, :m] = a
    aug[:m, m] = np.linalg.solve(lmat, u)
    return np.array([(expm(aug * tk) @ np.append(i0, 1.0))[:m] for tk in t])


def phasor(lmat, rtot, wave):
    """Route 1 (sine): I = (R + jωL)⁻¹·U, i(t) = Im(I·e^{jωt}) for v = V̂·sin(ωt + φ)."""
    s = wave["Sine"]
    assert s["offset"] == 0.0
    w = 2 * math.pi * s["f"]
    u = np.zeros(len(rtot), complex)
    u[0] = s["amplitude"] * np.exp(1j * s["phase"])
    cur = np.linalg.solve(np.diag(rtot) + 1j * w * lmat, u)
    return cur, w


def rk4(lmat, rtot, vsrc, i0, t_samples, h):
    """Route 2: classical RK4 with a fixed step h that hits every sample time."""
    linv = np.linalg.inv(lmat)

    def f(t, i):
        u = np.zeros(len(i))
        u[0] = vsrc(t)
        return linv @ (u - rtot * i)

    out, i, t = [], np.array(i0, float), 0.0
    for ts in t_samples:
        n = max(1, round((ts - t) / h))
        hh = (ts - t) / n if ts > t else 0.0
        for _ in range(n if ts > t else 0):
            k1 = f(t, i)
            k2 = f(t + hh / 2, i + hh / 2 * k1)
            k3 = f(t + hh / 2, i + hh / 2 * k2)
            k4 = f(t + hh, i + hh * k3)
            i = i + hh / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t += hh
        t = ts
        out.append(i.copy())
    return np.array(out)


def trapezoidal(lmat, rtot, vsrc, i0, t_stop, h, t_samples):
    """Route 3 (error estimate): trapezoidal rule at the fixed step h, samples interpolated
    linearly between steps (how a fixed-step trapezoidal solver reports them)."""
    m = len(rtot)
    rd = np.diag(rtot)
    lhs = lmat / h + rd / 2
    rhs_m = lmat / h - rd / 2
    n = math.ceil(t_stop / h - 1e-9)
    ts = np.linspace(0.0, t_stop, n + 1)
    xs = np.zeros((n + 1, m))
    xs[0] = i0
    u = np.zeros(m)
    for k in range(n):
        u0 = vsrc(ts[k])
        u1 = vsrc(ts[k + 1])
        u[:] = 0.0
        u[0] = 0.5 * (u0 + u1)
        xs[k + 1] = np.linalg.solve(lhs, rhs_m @ xs[k] + u)
    return np.array([[np.interp(t, ts, xs[:, j]) for j in range(m)] for t in t_samples])


def compute(inp: dict):
    """Exact samples of every probe (route 1, checked against route 2) and the trapezoidal
    estimate (route 3) at the case's sample times."""
    lmat, rtot, loads, i0, wave, _ = model(inp)
    t = np.array(inp["sample_times"])
    vsrc = source(wave)
    if "Dc" in wave:
        cur = exact_step(lmat, rtot, wave["Dc"]["value"], i0, t)
        cur2 = expm_step(lmat, rtot, wave["Dc"]["value"], i0, t)
        for a, b in zip(cur.ravel(), cur2.ravel(), strict=True):
            assert_close("step: eig vs expm", a, b, 1e-10, 1e-12)
    else:
        ph, w = phasor(lmat, rtot, wave)
        cur = np.array([np.imag(ph * np.exp(1j * w * tk)) for tk in t])
        # The case starts in the steady state: i(0) = Im(I).
        for k in range(len(i0)):
            assert_close(f"sine: i0 of winding {k + 1}", i0[k], np.imag(ph[k]), 1e-15, 1e-15)
    # RK4 at 0.1 ns: truncation (h/τ)⁴ ≈ 4e-12 for the fastest mode (τ ≈ 0.4 µs), rounding of
    # up to 4e5 steps ≈ 1e-11 of the scale.
    ref = rk4(lmat, rtot, vsrc, i0, t, 1e-10)
    scale = np.max(np.abs(cur), axis=0)
    for a, b in zip(cur, ref, strict=True):
        for j in range(len(a)):
            assert_close("exact vs RK4", b[j], a[j], 1e-9, 1e-9 * scale[j])
    fn = probes(inp, loads)
    result = {"samples": {name: [float(f(c)) for c in cur] for name, f in fn.items()}}
    trap = trapezoidal(lmat, rtot, vsrc, i0, inp["t_stop"], inp["dt_max"], t)
    est = {name: [float(f(c)) for c in trap] for name, f in fn.items()}
    return result, est


def check_tolerances(cid: str, est: dict) -> None:
    """Each case tolerance must be at least 10× the trapezoidal deviation at dt_max."""
    for e in load_case(cid)["expected"]:
        _, _, name, k = e["path"].split("/")
        dev = abs(est[name][int(k)] - e["value"])
        allowed = max(e.get("abs_tol", 0.0), e.get("rel_tol", 0.0) * abs(e["value"]))
        assert dev <= allowed / 10, f"{cid} {e['path']}: trapezoidal deviation {dev:.3e} > tol/10 = {allowed / 10:.3e}"


def main() -> int:
    results = {}
    for cid in CASES:
        res, est = compute(load_case(cid)["input"])
        check_tolerances(cid, est)
        results[cid] = res
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
