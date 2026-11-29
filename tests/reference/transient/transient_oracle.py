"""Shared first-principles models for the ``transient/*`` oracles (phase 4). Independent of Jouleon.

Routes:

- step responses and ring-down: ``scipy.integrate.solve_ivp`` (Radau / DOP853, rtol 1e-12) of the
  circuit ODE, plus an own fixed-step trapezoidal integration to check the time-step error
  estimate the case tolerance is based on;
- periodic steady state (PSS) of piecewise-linear (PWL) converters: exact. Each switching interval
  is a linear ODE x' = A_k·x + b_k, its flow over a time h is the matrix exponential of the
  augmented matrix [[A_k, b_k], [0, 0]]; the PSS start state solves (I − Φ)·x0 = φ (no shooting
  iterations, no time step). Period averages and RMS values are integrated with
  ``scipy.integrate.quad`` on the exact solution; a ``solve_ivp`` run over several periods from x0
  is a self-check that x0 is periodic.

All quantities in SI units (V, A, Ω, H, F, s, Hz, W).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

import numpy as np
from scipy import integrate, linalg

QUAD = dict(epsabs=1e-14, epsrel=1e-13, limit=400)


def trapezoidal(a: np.ndarray, b: np.ndarray, x0: np.ndarray, dt: float, n: int) -> np.ndarray:
    """Fixed-step trapezoidal rule for x' = A·x + b; returns the states at k·dt, k = 0..n."""
    i = np.eye(len(x0))
    lhs = i - 0.5 * dt * a
    rhs = i + 0.5 * dt * a
    out = [np.array(x0, dtype=float)]
    for _ in range(n):
        out.append(np.linalg.solve(lhs, rhs @ out[-1] + dt * b))
    return np.array(out)


def ivp_linear(a: np.ndarray, b: np.ndarray, x0, t_eval, **kw):
    """Tight ``solve_ivp`` (Radau, rtol 1e-12) of x' = A·x + b."""
    sol = integrate.solve_ivp(lambda t, x: a @ x + b, (0.0, float(t_eval[-1])), np.array(x0, float),
                              method=kw.pop("method", "Radau"), t_eval=t_eval, rtol=1e-12,
                              atol=1e-14, jac=a, dense_output=True, **kw)
    assert sol.success, sol.message
    return sol


@dataclass
class Segment:
    """One switching interval of a PWL circuit: x' = a·x + b for a duration ``h`` in s."""

    a: np.ndarray
    b: np.ndarray
    h: float


def flow(seg: Segment, x0: np.ndarray, t: float) -> np.ndarray:
    """Exact state after time t (0 ≤ t ≤ h) in the segment, from the augmented exponential."""
    n = len(x0)
    m = np.zeros((n + 1, n + 1))
    m[:n, :n], m[:n, n] = seg.a, seg.b
    e = linalg.expm(m * t)
    return e[:n, :n] @ x0 + e[:n, n]


def pss_start(segments: list[Segment]) -> np.ndarray:
    """Exact periodic start state x0 with x(T) = x0, from (I − Φ)·x0 = φ."""
    n = len(segments[0].b)
    phi, c = np.eye(n), np.zeros(n)
    for s in segments:
        m = np.zeros((n + 1, n + 1))
        m[:n, :n], m[:n, n] = s.a, s.b
        e = linalg.expm(m * s.h)
        phi, c = e[:n, :n] @ phi, e[:n, :n] @ c + e[:n, n]
    return np.linalg.solve(np.eye(n) - phi, c)


def segment_starts(segments: list[Segment], x0: np.ndarray) -> list[np.ndarray]:
    """State at the start of every segment of the periodic orbit."""
    xs, x = [], np.array(x0, float)
    for s in segments:
        xs.append(x)
        x = flow(s, x, s.h)
    assert np.allclose(x, x0, rtol=1e-11, atol=1e-11), (x, x0)
    return xs


def period_integral(segments, x0, func, which=None) -> float:
    """∫ func(k, x(t)) dt over the period (or over the segments listed in ``which``)."""
    total = 0.0
    for k, (s, xs) in enumerate(zip(segments, segment_starts(segments, x0))):
        if which is not None and k not in which:
            continue
        total += integrate.quad(lambda t: func(k, flow(s, xs, t)), 0.0, s.h, **QUAD)[0]
    return total


def extrema(segments, x0, func, n_grid: int = 2001) -> tuple[float, float]:
    """Min and max of func(k, x(t)) over one period: dense grid, then bounded refinement."""
    from scipy import optimize

    lo, hi = math.inf, -math.inf
    for k, (s, xs) in enumerate(zip(segments, segment_starts(segments, x0))):
        ts = np.linspace(0.0, s.h, n_grid)
        vals = np.array([func(k, flow(s, xs, t)) for t in ts])
        for sign, arg in ((1.0, int(np.argmin(vals))), (-1.0, int(np.argmax(vals)))):
            a, b = ts[max(arg - 1, 0)], ts[min(arg + 1, n_grid - 1)]
            r = optimize.minimize_scalar(lambda t: sign * func(k, flow(s, xs, t)), bounds=(a, b),
                                         method="bounded", options={"xatol": 1e-16 + 1e-12 * s.h})
            v = min(sign * r.fun, sign * vals[arg]) if sign > 0 else max(-r.fun, vals[arg])
            if sign > 0:
                lo = min(lo, v)
            else:
                hi = max(hi, v)
    return lo, hi


def check_periodic_by_ivp(segments, x0, periods: int = 3) -> None:
    """Self-check: integrating the switched ODE with solve_ivp from x0 returns to x0."""
    x = np.array(x0, float)
    for _ in range(periods):
        for s in segments:
            sol = integrate.solve_ivp(lambda t, y, s=s: s.a @ y + s.b, (0.0, s.h), x,
                                      method="DOP853", rtol=1e-12, atol=1e-12)
            x = sol.y[:, -1]
    scale = np.maximum(np.abs(x0), 1.0)
    assert np.all(np.abs(x - x0) <= 1e-8 * scale), (x, x0)


# --- synchronous buck, states x = [i_L (A), v_C (V)] -------------------------------------------


@dataclass
class Buck:
    """Synchronous buck with ideal complementary switches (no dead time).

    v_in (V), duty (–), f_sw (Hz), l (H), r_l (Ω), c_out (F), esr (Ω), r_hs / r_ls on-resistance
    (Ω, 0 = ideal), load either ``r_load`` (Ω) or a constant current sink ``i_load`` (A).
    """

    v_in: float
    duty: float
    f_sw: float
    l: float
    c_out: float
    r_l: float = 0.0
    esr: float = 0.0
    r_hs: float = 0.0
    r_ls: float = 0.0
    r_load: float | None = None
    i_load: float | None = None

    def _ab(self, on: bool) -> Segment:
        l, c, esr, r_l = self.l, self.c_out, self.esr, self.r_l
        r_sw = self.r_hs if on else self.r_ls
        v_src = self.v_in if on else 0.0
        if self.r_load is not None:
            r = self.r_load
            # v_out = (R·v_C + R·ESR·i_L)/(R + ESR); i_C = i_L − v_out/R
            k = r / (r + esr)
            vo = np.array([esr * k, k])  # v_out = vo · x
            ic = np.array([1.0, 0.0]) - vo / r
            b_ic = 0.0
            b_vo = 0.0
        else:
            vo = np.array([esr, 1.0])
            ic = np.array([1.0, 0.0])
            b_ic = -self.i_load
            b_vo = -esr * self.i_load
        di = (np.array([-(r_sw + r_l), 0.0]) - vo) / l
        a = np.array([di, ic / c])
        b = np.array([(v_src - b_vo) / l, b_ic / c])
        return a, b, vo, b_vo

    def segments(self) -> list[Segment]:
        period = 1.0 / self.f_sw
        a1, b1, _, _ = self._ab(True)
        a0, b0, _, _ = self._ab(False)
        return [Segment(a1, b1, self.duty * period), Segment(a0, b0, (1.0 - self.duty) * period)]

    def v_out(self, x: np.ndarray) -> float:
        _, _, vo, b_vo = self._ab(True)
        return float(vo @ x + b_vo)

    def i_out(self, x: np.ndarray) -> float:
        return self.v_out(x) / self.r_load if self.r_load is not None else float(self.i_load)


def buck_pss(bk: Buck) -> dict:
    """Exact PSS of the buck: averages, RMS, ripple, powers and loss terms per period."""
    segs = bk.segments()
    x0 = pss_start(segs)
    check_periodic_by_ivp(segs, x0)
    period = 1.0 / bk.f_sw

    def avg(f, which=None):
        return period_integral(segs, x0, f, which) / period

    i_l = lambda k, x: x[0]  # noqa: E731
    v_o = lambda k, x: bk.v_out(x)  # noqa: E731
    i_c = lambda k, x: x[0] - bk.i_out(x)  # noqa: E731
    il_min, il_max = extrema(segs, x0, i_l)
    vo_min, vo_max = extrema(segs, x0, v_o)
    p_in = avg(lambda k, x: bk.v_in * x[0], which={0})
    p_out = avg(lambda k, x: bk.v_out(x) * bk.i_out(x))
    i2_hs = avg(lambda k, x: x[0] ** 2, which={0})
    i2_ls = avg(lambda k, x: x[0] ** 2, which={1})
    losses = {
        "high_side": bk.r_hs * i2_hs,
        "low_side": bk.r_ls * i2_ls,
        "inductor": bk.r_l * (i2_hs + i2_ls),
        "esr": bk.esr * avg(lambda k, x: i_c(k, x) ** 2),
    }
    starts = segment_starts(segs, x0)
    return {
        "x0": x0,
        "i_l": {"avg": avg(i_l), "rms": math.sqrt(i2_hs + i2_ls), "min": il_min, "max": il_max,
                "pp": il_max - il_min},
        "v_out": {"avg": avg(v_o), "min": vo_min, "max": vo_max, "pp": vo_max - vo_min},
        "i_hs": {"avg": avg(i_l, which={0}), "rms": math.sqrt(i2_hs)},
        "i_ls": {"avg": avg(i_l, which={1}), "rms": math.sqrt(i2_ls)},
        "i_valley": float(starts[0][0]),  # HS turn-on current (A)
        "i_peak": float(starts[1][0]),  # HS turn-off current (A)
        "p_in": p_in,
        "p_out": p_out,
        "losses": losses,
    }


def switch_r_on(spec) -> float:
    """On-resistance in Ω of a template switch given as ``{"r_on": Ω}`` (0 = ideal)."""
    if isinstance(spec, dict) and "r_on" in spec:
        return float(spec["r_on"])
    raise ValueError(f"switch {spec!r}: only {{'r_on': ...}} here; library parts in the case oracle")


def buck_from_input(inp: dict, r_hs: float | None = None, r_ls: float | None = None) -> Buck:
    """``Buck`` model from a ``periodic_steady_state`` input with ``"template": "buck"``."""
    assert inp["template"] == "buck" and inp.get("t_dead", 0.0) == 0.0
    load = inp["load"]
    return Buck(v_in=inp["v_in"], duty=inp["duty"], f_sw=inp["f_sw"], l=inp["l"],
                c_out=inp["c_out"], r_l=inp.get("r_l", 0.0), esr=inp.get("esr", 0.0),
                r_hs=switch_r_on(inp["high_side"]) if r_hs is None else r_hs,
                r_ls=switch_r_on(inp["low_side"]) if r_ls is None else r_ls,
                r_load=load.get("r"), i_load=load.get("i"))


def stats(d: dict) -> dict:
    """Plain floats for a ``signals`` entry."""
    return {k: float(v) for k, v in d.items()}


def run_with_case_tolerances(oracle_file: str, compute) -> None:
    """For cases whose expected values are closed-form *approximations* of the exact PSS.

    Compares the oracle's exact result with every expected entry using the entry's own
    tolerance (the case tolerance is the written error estimate of the approximation, so the
    exact solution must lie inside it) and prints how much of the budget is used.
    Exit 0 when all agree, 1 otherwise.
    """
    import oracle_util

    case = oracle_util.load_case(oracle_file)
    got_all = compute(case["input"])
    failed = 0
    print(f"oracle {case['id']} (exact PSS vs. closed-form expected value, case tolerances)")
    for e in case["expected"]:
        got = float(oracle_util.json_pointer(got_all, e["path"]))
        want = float(e["value"])
        allowed = max(e.get("abs_tol", 0.0), e.get("rel_tol", 0.0) * abs(want))
        dev = abs(got - want)
        ok = math.isfinite(got) and dev <= allowed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {e['path']}: exact {got:.12g}, case {want:.12g}, "
              f"rel. dev {dev / abs(want) if want else dev:.2e} ({dev / allowed:.0%} of tolerance)")
    n = len(case["expected"])
    print(f"{'FAILED' if failed else 'passed'}: {n - failed}/{n} values agree")
    sys.exit(1 if failed else 0)
