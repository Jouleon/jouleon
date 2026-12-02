"""Resonant-converter models for the CLL (LLC) and CLLC oracles (V23-VER-02).

Two independent models of a full bridge driving a resonant tank, a transformer N_p:N_s
(n = N_p/N_s, everything referred to the primary) and a full-bridge rectifier (diodes or ideal
synchronous rectification) onto a constant DC voltage V_out:

1. **FHA** (first-harmonic approximation; Steigerwald, IEEE Trans. Power Electron. 3(2), 1988):
   square waves replaced by their fundamentals (4/π)·V, the rectifier by
   R_ac = 8·n²·R_L/π², R_L = V_out/I_out. For the CLL / LLC tank (C_s–L_s in series, L_p
   across the transformer) the gain is M = n·V_out/V_in = 1/|1 + (1/k)(1 − 1/f_n²) +
   j·Q·(f_n − 1/f_n)| with k = L_p/L_s, f_n = f/f_r, f_r = 1/(2π√(L_s·C_s)),
   Q = √(L_s/C_s)/R_ac. With V_in, V_out and f given, Q (hence the load) follows from M.
2. **Exact time domain**: ideal switches without dead time, ideal rectifier (conducts in the
   direction of its current, blocks while |v| < n·V_out), piecewise-linear modes solved by the
   matrix exponential, events located on the exact solution, periodic steady state by Newton
   shooting on the half-wave symmetry x(T/2) = −x(0).

Standard library and NumPy only; never imports Jouleon.
"""

from __future__ import annotations

import cmath
import math

import numpy as np

from v23_common import PiecewiseLti, affine_step

FOUR_OVER_PI = 4.0 / math.pi


# ---------------------------------------------------------------------------------------------
# FHA
# ---------------------------------------------------------------------------------------------


def fha_cll(v_in, v_out, n, l_s, c_s, l_p, f):
    """FHA operating point of the CLL / LLC tank at the given voltages and frequency."""
    w = 2 * math.pi * f
    f_r = 1.0 / (2 * math.pi * math.sqrt(l_s * c_s))
    fn = f / f_r
    k = l_p / l_s
    z0 = math.sqrt(l_s / c_s)
    m = n * v_out / v_in
    a = 1.0 + (1.0 / k) * (1.0 - 1.0 / fn**2)
    b = fn - 1.0 / fn
    q2 = (1.0 / m**2 - a * a) / (b * b)
    if q2 <= 0:
        raise ValueError(f"no FHA operating point: M = {m} unreachable at f_n = {fn}")
    q = math.sqrt(q2)
    r_ac = z0 / q
    r_l = math.pi**2 * r_ac / (8 * n * n)
    v_ac_out = FOUR_OVER_PI * n * v_out  # amplitude of the referred rectifier-input fundamental
    i_load = v_ac_out / r_ac  # amplitude, in phase with v_ac_out
    i_mag = v_ac_out / (w * l_p)  # amplitude, lagging by 90°
    # Phasors with the rectifier-input fundamental as the reference (angle 0).
    i_s = complex(i_load, -i_mag)
    z_s = complex(0.0, w * l_s - 1.0 / (w * c_s))
    v_in_ac = v_ac_out + z_s * i_s
    # Shift the reference to the bridge voltage: its fundamental (4/π)V_in·sin(ωt) has angle 0.
    rot = cmath.exp(-1j * cmath.phase(v_in_ac))
    i_s_b = i_s * rot
    p = v_out**2 / r_l
    return {
        "f_r_hz": f_r,
        "gain": m,
        "q": q,
        "r_ac_ohm": r_ac,
        "r_load_ohm": r_l,
        "p_out_w": p,
        "i_out_a": v_out / r_l,
        "i_in_avg_a": p / v_in,
        "tank_rms_a": abs(i_s) / math.sqrt(2),
        "magnetizing_rms_a": i_mag / math.sqrt(2),
        "rectifier_ac_rms_a": i_load / math.sqrt(2),
        # Tank current when the bridge voltage steps to +V_in (sin(ωt) crossing zero upwards):
        # Im(I·e^{jωt}) at ωt = 0.
        "i_switch_a": i_s_b.imag,
        "phase_deg": math.degrees(cmath.phase(v_in_ac) - cmath.phase(i_s)),
        "check_v_in_ac": abs(v_in_ac) / (FOUR_OVER_PI * v_in),
    }


def fha_cllc(v_in, v_out, n, l_r1, c_r1, l_r2, c_r2, l_m, f):
    """FHA operating point of the CLLC tank (secondary tank referred with n²)."""
    w = 2 * math.pi * f
    z1 = complex(0.0, w * l_r1 - 1.0 / (w * c_r1))
    zm = complex(0.0, w * l_m)
    z2r = complex(0.0, w * n * n * l_r2 - 1.0 / (w * c_r2 / (n * n)))
    m_target = n * v_out / v_in

    def gain(r_ac):
        z2 = z2r + r_ac
        zp = zm * z2 / (zm + z2)
        return abs(zp / (z1 + zp) * r_ac / z2)

    # |H| grows with R_ac at these points; bracket on a log grid, then bisect.
    grid = np.logspace(-3, 5, 4001)
    vals = np.array([gain(r) for r in grid]) - m_target
    idx = np.where(np.sign(vals[:-1]) != np.sign(vals[1:]))[0]
    if len(idx) != 1:
        raise ValueError(f"FHA gain M = {m_target} has {len(idx)} solutions in R_ac")
    lo, hi = grid[idx[0]], grid[idx[0] + 1]
    glo = gain(lo) - m_target
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        gm = gain(mid) - m_target
        if (gm > 0) == (glo > 0):
            lo, glo = mid, gm
        else:
            hi = mid
        if hi / lo - 1 < 1e-15:
            break
    r_ac = math.sqrt(lo * hi)
    v_ac_out = FOUR_OVER_PI * n * v_out
    i2 = complex(v_ac_out / r_ac, 0.0)
    v_m = i2 * (z2r + r_ac)
    i_m = v_m / zm
    i1 = i2 + i_m
    v_in_ac = v_m + z1 * i1
    rot = cmath.exp(-1j * cmath.phase(v_in_ac))
    r_l = math.pi**2 * r_ac / (8 * n * n)
    p = v_out**2 / r_l
    return {
        "f_r_hz": 1.0 / (2 * math.pi * math.sqrt(l_r1 * c_r1)),
        "gain": m_target,
        "r_ac_ohm": r_ac,
        "r_load_ohm": r_l,
        "p_out_w": p,
        "i_out_a": v_out / r_l,
        "i_in_avg_a": p / v_in,
        "primary_tank_rms_a": abs(i1) / math.sqrt(2),
        # Secondary tank current in the secondary winding (not referred): n·I_2'.
        "secondary_tank_rms_a": n * abs(i2) / math.sqrt(2),
        "magnetizing_rms_a": abs(i_m) / math.sqrt(2),
        "i_switch_a": (i1 * rot).imag,
        "phase_deg": math.degrees(cmath.phase(v_in_ac) - cmath.phase(i1)),
        "check_v_in_ac": abs(v_in_ac) / (FOUR_OVER_PI * v_in),
    }


# ---------------------------------------------------------------------------------------------
# Exact time domain
# ---------------------------------------------------------------------------------------------


def _integrate_pieces(sim, pieces, funcs, n_sub=4000):
    """∫ f(x) dt over the recorded pieces (Simpson, n_sub intervals per piece) for each f."""
    out = np.zeros(len(funcs))
    for t0, t1, mode, x0 in pieces:
        drive = +1
        a, b = sim.rhs(mode, drive)
        tau = np.linspace(0.0, t1 - t0, n_sub + 1)
        xs = np.array([affine_step(a, b, x0, t) for t in tau])
        h = (t1 - t0) / n_sub
        wts = np.ones(n_sub + 1)
        wts[1:-1:2] = 4
        wts[2:-1:2] = 2
        for j, fn in enumerate(funcs):
            vals = np.array([fn(x, mode) for x in xs])
            out[j] += h / 3 * np.dot(wts, vals)
    return out


class Cll:
    """Exact time-domain CLL / LLC: states x = [i_s (L_s), v_c (C_s), i_m (L_p)], referred to
    the primary; rectifier mode r ∈ {+1, −1, 0} (conducting with v_Lp = r·n·V_out, or blocking
    with i_s = i_m)."""

    def __init__(self, v_in, v_out, n, l_s, c_s, l_p, f):
        self.v_in, self.v_o, self.n = v_in, v_out, n
        self.l_s, self.c_s, self.l_p, self.f = l_s, c_s, l_p, f
        self.vo_ref = n * v_out
        self.sim = PiecewiseLti(self.rhs, self.guard, self.next_mode, 0.5 / f)

    def rhs(self, r, drive):
        v = drive * self.v_in
        if r == 0:
            ll = self.l_s + self.l_p
            a = np.array([[0, -1 / ll, 0], [1 / self.c_s, 0, 0], [0, -1 / ll, 0]])
            b = np.array([v / ll, 0, v / ll])
        else:
            a = np.array([[0, -1 / self.l_s, 0], [1 / self.c_s, 0, 0], [0, 0, 0]])
            b = np.array([(v - r * self.vo_ref) / self.l_s, 0, r * self.vo_ref / self.l_p])
        return a, b

    def v_m_blocking(self, drive, x):
        return self.l_p * (drive * self.v_in - x[1]) / (self.l_s + self.l_p)

    def guard(self, r, drive, x):
        if r == 0:
            return self.vo_ref**2 - self.v_m_blocking(drive, x) ** 2
        return r * (x[0] - x[2])

    def next_mode(self, r, drive, x):
        i_r = x[0] - x[2]
        eps = 1e-12 * max(1.0, abs(x[0]))
        if i_r > eps:
            return +1
        if i_r < -eps:
            return -1
        v_m = self.v_m_blocking(drive, x)
        if abs(v_m) < self.vo_ref:
            return 0
        return +1 if v_m > 0 else -1

    def steady_state(self, x_guess):
        x0 = self.sim.shoot(np.array(x_guess, dtype=float))
        x_end, _, pieces = self.sim.half_period(x0, None, +1, record=True)
        t_half = 0.5 / self.f
        funcs = [
            lambda x, r: x[0],  # i_s → input DC current
            lambda x, r: x[0] ** 2,
            lambda x, r: x[2] ** 2,
            lambda x, r: abs(x[0] - x[2]) if r != 0 else 0.0,  # rectified secondary (referred)
            lambda x, r: (x[0] - x[2]) ** 2,
        ]
        i_s, i_s2, i_m2, i_rect, i_r2 = _integrate_pieces(self.sim, pieces, funcs) / t_half
        conduction = sum(p[1] - p[0] for p in pieces if p[2] != 0) / t_half
        p_in = self.v_in * i_s
        i_out = self.n * i_rect
        return {
            "x0": x0,
            "residual": float(np.max(np.abs(x_end + x0))),
            "p_in_w": p_in,
            "p_out_w": self.v_o * i_out,
            "i_in_avg_a": i_s,
            "i_out_a": i_out,
            "tank_rms_a": math.sqrt(i_s2),
            "magnetizing_rms_a": math.sqrt(i_m2),
            # Secondary winding RMS (not referred): n·rms(i_s − i_m).
            "secondary_rms_a": self.n * math.sqrt(i_r2),
            "i_switch_a": x0[0],
            "rectifier_conduction_fraction": conduction,
            "modes": [p[2] for p in pieces],
            "t_events": [p[1] for p in pieces],
        }


class Cllc:
    """Exact time-domain CLLC: states x = [i_1 (L_r1), v_c1, i_2' (L_r2 referred, towards the
    rectifier), v_c2' (referred)]; magnetizing current i_m = i_1 − i_2'; rectifier mode r."""

    def __init__(self, v_in, v_out, n, l_r1, c_r1, l_r2, c_r2, l_m, f):
        self.v_in, self.v_o, self.n = v_in, v_out, n
        self.l1, self.c1, self.lm = l_r1, c_r1, l_m
        self.l2, self.c2 = n * n * l_r2, c_r2 / (n * n)
        self.f = f
        self.vo_ref = n * v_out
        self.sim = PiecewiseLti(self.rhs, self.guard, self.next_mode, 0.5 / f)

    def rhs(self, r, drive):
        v = drive * self.v_in
        l1, l2, lm = self.l1, self.l2, self.lm
        if r == 0:
            a = np.zeros((4, 4))
            b = np.zeros(4)
            a[0, 1] = -1 / (l1 + lm)
            b[0] = v / (l1 + lm)
            a[1, 0] = 1 / self.c1
            return a, b
        # [[l1 + lm, −lm], [lm, −(lm + l2)]]·[di1, di2] = [v − v_c1, v_c2 + r·n·V_out]
        mat = np.array([[l1 + lm, -lm], [lm, -(lm + l2)]])
        inv = np.linalg.inv(mat)
        a = np.zeros((4, 4))
        b = np.zeros(4)
        # rhs vector = [−v_c1 + v, v_c2 + r·vo] = C·x + d
        c = np.array([[0, -1, 0, 0], [0, 0, 0, 1]], dtype=float)
        d = np.array([v, r * self.vo_ref])
        a[0:2, :] = inv @ c
        b[0:2] = inv @ d
        # derivative rows are [di1, di2] → states 0 and 2
        a_full = np.zeros((4, 4))
        b_full = np.zeros(4)
        a_full[0, :] = a[0, :]
        a_full[2, :] = a[1, :]
        b_full[0] = b[0]
        b_full[2] = b[1]
        a_full[1, 0] = 1 / self.c1
        a_full[3, 2] = 1 / self.c2
        return a_full, b_full

    def v_b_blocking(self, drive, x):
        di1 = (drive * self.v_in - x[1]) / (self.l1 + self.lm)
        return self.lm * di1 - x[3]

    def guard(self, r, drive, x):
        if r == 0:
            return self.vo_ref**2 - self.v_b_blocking(drive, x) ** 2
        return r * x[2]

    def next_mode(self, r, drive, x):
        eps = 1e-12 * max(1.0, abs(x[0]))
        if x[2] > eps:
            return +1
        if x[2] < -eps:
            return -1
        v_b = self.v_b_blocking(drive, x)
        if abs(v_b) < self.vo_ref:
            return 0
        return +1 if v_b > 0 else -1

    def steady_state(self, x_guess):
        x0 = self.sim.shoot(np.array(x_guess, dtype=float))
        x_end, _, pieces = self.sim.half_period(x0, None, +1, record=True)
        t_half = 0.5 / self.f
        funcs = [
            lambda x, r: x[0],
            lambda x, r: x[0] ** 2,
            lambda x, r: x[2] ** 2,
            lambda x, r: (x[0] - x[2]) ** 2,
            lambda x, r: abs(x[2]) if r != 0 else 0.0,
        ]
        i_1, i_12, i_22, i_m2, i_rect = _integrate_pieces(self.sim, pieces, funcs) / t_half
        conduction = sum(p[1] - p[0] for p in pieces if p[2] != 0) / t_half
        i_out = self.n * i_rect
        return {
            "x0": x0,
            "residual": float(np.max(np.abs(x_end + x0))),
            "p_in_w": self.v_in * i_1,
            "p_out_w": self.v_o * i_out,
            "i_in_avg_a": i_1,
            "i_out_a": i_out,
            "primary_tank_rms_a": math.sqrt(i_12),
            "secondary_tank_rms_a": self.n * math.sqrt(i_22),
            "magnetizing_rms_a": math.sqrt(i_m2),
            "i_switch_a": x0[0],
            "i_switch_secondary_a": self.n * x0[2],
            "rectifier_conduction_fraction": conduction,
            "modes": [p[2] for p in pieces],
            "t_events": [p[1] for p in pieces],
        }
