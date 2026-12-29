"""Shared independent thermal routines for the ``thermal/*`` oracles. NumPy/SciPy only.

- ``step_response``: response of a linear state-space model to a power step, from the matrix
  exponential (Van Loan block form), i.e. without using any closed-form exponential sum.
- ``foster_state_space`` / ``cauer_state_space``: the two RC network forms as state-space models.
- ``foster_to_cauer_exact``: Foster -> Cauer by continued-fraction expansion in exact rational
  arithmetic (``fractions.Fraction``), so the reference values carry no floating-point
  conditioning error.
- ``steady_network``: steady-state nodal solve (``numpy.linalg.solve``) of a thermal network.
- ``shared_sink_coupled``: electro-thermal fixed point of devices on one heat sink as a linear
  system, with the runaway criterion (spectral radius of the loop gain).

Units: R in K/W, C in J/K, tau in s, power in W, temperatures in °C, differences in K.
"""

from __future__ import annotations

from fractions import Fraction

import numpy as np
from scipy.linalg import expm


def step_response(a: np.ndarray, b: np.ndarray, c: np.ndarray, t: float) -> float:
    """y(t) = c · (∫_0^t e^{A s} ds) · b for a unit step input at t = 0 (zero initial state).

    Van Loan: expm([[A, b], [0, 0]]·t) has ∫_0^t e^{A s} ds · b as its top-right column.
    """
    n = a.shape[0]
    big = np.zeros((n + 1, n + 1))
    big[:n, :n] = a
    big[:n, n] = b
    x = expm(big * t)[:n, n]
    return float(c @ x)


def foster_state_space(r: list[float], tau: list[float]):
    """Foster network: independent RC pairs in series, C_i = tau_i / R_i.

    State T_i (K) = temperature drop over pair i: C_i·dT_i/dt = P − T_i / R_i. Output Σ T_i.
    """
    r, tau = np.asarray(r, float), np.asarray(tau, float)
    c_th = tau / r
    a = np.diag(-1.0 / (r * c_th))
    b = 1.0 / c_th
    return a, b, np.ones(len(r))


def cauer_state_space(r: list[float], c_th: list[float]):
    """Cauer ladder: node k has C_k to the reference, R_k from node k to node k+1, R_n to the
    reference (case/ambient, fixed temperature). Power enters node 1 (junction); output T_1.

    C_k·dT_k/dt = (T_{k-1} − T_k)/R_{k-1} − (T_k − T_{k+1})/R_k, with T_{n+1} = 0.
    """
    n = len(r)
    g = 1.0 / np.asarray(r, float)
    c_th = np.asarray(c_th, float)
    a = np.zeros((n, n))
    for k in range(n):
        a[k, k] -= g[k]
        if k + 1 < n:
            a[k, k + 1] += g[k]
        if k > 0:
            a[k, k] -= g[k - 1]
            a[k, k - 1] += g[k - 1]
    a /= c_th[:, None]
    b = np.zeros(n)
    b[0] = 1.0 / c_th[0]
    cvec = np.zeros(n)
    cvec[0] = 1.0
    return a, b, cvec


# --- exact polynomial arithmetic (coefficient lists, highest power first) -----------------

def _trim(p):
    while len(p) > 1 and p[0] == 0:
        p = p[1:]
    return p


def _mul(p, q):
    out = [Fraction(0)] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            out[i + j] += x * y
    return out


def _add(p, q):
    n = max(len(p), len(q))
    p = [Fraction(0)] * (n - len(p)) + list(p)
    q = [Fraction(0)] * (n - len(q)) + list(q)
    return _trim([x + y for x, y in zip(p, q)])


def _sub(p, q):
    return _add(p, [-x for x in q])


def foster_to_cauer_exact(r: list[str], tau: list[str]) -> tuple[list[Fraction], list[Fraction]]:
    """Cauer (R_k, C_k) of a Foster network, exact. Inputs as decimal strings.

    Z(s) = Σ R_i / (1 + s·tau_i) = N(s)/D(s). Expansion about s = ∞ (Cauer first form):
    Y = D/N = s·C_1 + Y_1, 1/Y_1 = R_1 + Z_2, 1/Z_2 = s·C_2 + Y_2, ... Each step removes the
    leading term, so deg D − deg N = 1 for the admittance step and deg N = deg D for the
    impedance step.
    """
    rs = [Fraction(x) for x in r]
    ts = [Fraction(x) for x in tau]
    den = [Fraction(1)]
    for t in ts:
        den = _mul(den, [t, Fraction(1)])
    num = [Fraction(0)]
    for i, ri in enumerate(rs):
        term = [ri]
        for j, t in enumerate(ts):
            if j != i:
                term = _mul(term, [t, Fraction(1)])
        num = _add(num, term)
    num, den = _trim(num), _trim(den)
    r_out, c_out = [], []
    # Admittance Y = den/num; impedance Z = num/den.
    y_num, y_den = den, num
    while True:
        # Admittance step: Y = s·C + remainder, deg(y_num) = deg(y_den) + 1.
        assert len(y_num) == len(y_den) + 1
        c_k = y_num[0] / y_den[0]
        rem = _sub(y_num, _mul([c_k, Fraction(0)], y_den))  # numerator of Y − s·C
        c_out.append(c_k)
        # Impedance step: Z' = y_den / rem = R + remainder, equal degrees.
        z_num, z_den = y_den, rem
        assert len(z_num) == len(z_den)
        r_k = z_num[0] / z_den[0]
        r_out.append(r_k)
        rem2 = _sub(z_num, [r_k * x for x in z_den])
        if rem2 == [0]:
            break
        y_num, y_den = z_den, rem2
    return r_out, c_out


def steady_network(n_nodes: int, resistors, sources) -> np.ndarray:
    """Node temperature rises (K) over the reference of a resistor network with heat sources.

    ``resistors``: (a, b, R) with node indices or None for the reference; ``sources``: (node, P).
    """
    g = np.zeros((n_nodes, n_nodes))
    q = np.zeros(n_nodes)
    for a, b, r in resistors:
        cond = 1.0 / r
        for x in (a, b):
            if x is not None:
                g[x, x] += cond
        if a is not None and b is not None:
            g[a, b] -= cond
            g[b, a] -= cond
    for node, p in sources:
        q[node] += p
    return np.linalg.solve(g, q)


def shared_sink_coupled(inp: dict) -> dict:
    """Devices on one sink with P_i = p_fixed_i + p_cond_25_i·(1 + alpha_i·(T_j,i − 25 °C)).

    Temperature rises theta = T_j − T_a satisfy theta = M·P with M = R_sa·1·1ᵀ + diag(R_jc + R_cs).
    P is affine in theta: P = q + D·theta, q_i = p_fixed_i + p_cond_25_i·(1 + alpha_i·(T_a − 25)),
    D = diag(p_cond_25_i·alpha_i). So (I − M·D)·theta = M·q, a linear system. A non-negative
    solution exists iff the spectral radius rho(M·D) < 1 (M-matrix theorem); otherwise the
    fixed-point iteration diverges: thermal runaway.
    """
    devs, t_a, r_sa = inp["devices"], inp["t_ambient"], inp["r_th_sink_ambient"]
    n = len(devs)
    r_dev = np.array([d["r_th_jc"] + d["r_th_case_sink"] for d in devs])
    m = r_sa * np.ones((n, n)) + np.diag(r_dev)
    c = np.array([d.get("p_cond_25_w", 0.0) for d in devs])
    al = np.array([d.get("alpha_per_k", 0.0) for d in devs])
    q = np.array([d["p_fixed_w"] for d in devs]) + c * (1 + al * (t_a - 25.0))
    md = m @ np.diag(c * al)
    rho = max(abs(np.linalg.eigvals(md)))
    if rho >= 1.0:
        raise ValueError(f"thermal runaway: spectral radius of the loop gain {rho:.6g} >= 1")
    theta = np.linalg.solve(np.eye(n) - md, m @ q)
    p = q + c * al * theta
    # Cross-check with the nodal network at the converged powers.
    res, src = [(2 * n, None, r_sa)], []
    for i, d in enumerate(devs):
        res += [(2 * i, 2 * i + 1, d["r_th_jc"]), (2 * i + 1, 2 * n, d["r_th_case_sink"])]
        src.append((2 * i, p[i]))
    rise = steady_network(2 * n + 1, res, src)
    assert np.allclose(rise[0:2 * n:2], theta, rtol=1e-12, atol=0)
    return {
        "loop_gain_spectral_radius": float(rho),
        "t_sink_c": t_a + rise[2 * n],
        "devices": [{"t_case_c": t_a + rise[2 * i + 1], "t_j_c": t_a + theta[i],
                     "power_w": p[i]} for i in range(n)],
    }



def drawn_two_chips(inp: dict) -> dict:
    """Two chips on a drawn heat sink (tool ``circuit_losses``), each heated by a diode that conducts a
    constant current I: P(T_j) = V_0(T_j)·I + r(T_j)·I², linear in T_j.

    Nodes: chip 1, chip 2, sink; R1, R2 chip to sink, Rlat between the chips, Rsa sink to ambient,
    C1, C2, Csink to ambient. With P = p + s·(T − T_a) the rise θ over the ambient temperature obeys
    C·θ' = −(G − diag s)·θ + p. Steady state: a linear solve. From ambient: matrix exponential.
    The values of the parts come from the schematic, the data of the diode from its record.
    """
    project = inp["project"]
    study = project["study"]
    sym = {s["name"]: s["params"] for s in study["schematic"]["symbols"] if "params" in s}
    # Diode of the library record example-igbt-1200v-100a (reference 25 °C).
    v_0, v_tc, r_0, r_tc = 1.0, -2e-3, 0.008, 0.002
    t_a = project["thermal"]["t_ambient"]
    i = np.array([sym[k]["waveform"]["Dc"]["value"] for k in ("I1", "I2")] + [0.0])
    p = (v_0 + v_tc * (t_a - 25.0)) * i + r_0 * (1.0 + r_tc * (t_a - 25.0)) * i**2
    s = v_tc * i + r_0 * r_tc * i**2
    g = np.zeros((3, 3))
    for a, b, name in ((0, 2, "R1"), (1, 2, "R2"), (0, 1, "Rlat"), (2, None, "Rsa")):
        cond = 1.0 / sym[name]["r_th"]
        g[a, a] += cond
        if b is not None:
            g[b, b] += cond
            g[a, b] -= cond
            g[b, a] -= cond
    m = g - np.diag(s)
    analysis = study["analysis"]
    over_time = analysis["junction_over_time"]
    if over_time["start"]["type"] == "steady_state":
        end = np.linalg.solve(m, p)
        mean = end
    else:
        c = np.array([sym[k]["c_th"] for k in ("C1", "C2", "Csink")])
        # Van Loan: the columns of the block exponential hold θ(t) and its integral.
        big = np.zeros((5, 5))
        big[:3, :3] = -m / c[:, None]
        big[:3, 3] = p / c
        big[3, 4] = 1.0
        stop, window = analysis["t_stop"], analysis["period"]
        assert np.linalg.eigvals(big[:3, :3]).real.max() < 0.0
        rise = lambda t: expm(big * t)[:3, 3]  # noqa: E731
        area = lambda t: expm(big * t)[:3, 4]  # noqa: E731
        end = rise(stop)
        mean = (area(stop) - area(stop - window)) / window
    loss = p + s * mean
    t_mean, t_end = t_a + mean, t_a + end
    idle = {"total_w": 0.0}
    chips = [{"total_w": loss[k], "t_j_c": t_mean[k], "t_j_peak_c": t_end[k]} for k in (0, 1)]
    return {
        "device_loss_w": loss[0] + loss[1],
        "devices": [idle, chips[0], idle, chips[1]],
        "t_sink_mean": t_mean[2],
    }
