"""Shared helpers for the v2.3.0 topology oracles (``tests/oracle/v23_*.py``, V23-VER-02).

Standard library and NumPy only (no SciPy needed). Nothing here imports or runs Jouleon.

- :func:`pwl_mean`, :func:`pwl_rms`: exact average and RMS of a piecewise-linear waveform given
  by breakpoints (closed form per segment: mean (a + b)/2, mean square (a² + ab + b²)/3).
- :func:`sampled_mean`, :func:`sampled_rms`: the same by dense sampling and the trapezoidal rule,
  the independent numerical route used as a self-check of the closed forms.
- :func:`expm`: matrix exponential (scaling and squaring of a Taylor series), for the exact
  solution of linear circuit modes x' = A·x + b.
- :class:`PiecewiseLti`: event-driven exact integration of a switched linear circuit and a
  Newton shooting method for its (half-wave symmetric) periodic steady state.
- :func:`check_cases`: compares oracle results with several ``case.json`` files and returns
  the exit code.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle_common  # noqa: E402  (standard-library helper next to this file)


# ---------------------------------------------------------------------------------------------
# Piecewise-linear waveforms
# ---------------------------------------------------------------------------------------------


def pwl_mean(t: list[float], y: list[float]) -> float:
    """Average over [t[0], t[-1]] of the piecewise-linear waveform through (t_k, y_k).

    A jump is two breakpoints at the same time (a zero-length segment contributes nothing).
    """
    total = 0.0
    for k in range(len(t) - 1):
        total += (t[k + 1] - t[k]) * (y[k] + y[k + 1]) / 2.0
    return total / (t[-1] - t[0])


def pwl_rms(t: list[float], y: list[float]) -> float:
    """RMS over [t[0], t[-1]] of the piecewise-linear waveform through (t_k, y_k)."""
    total = 0.0
    for k in range(len(t) - 1):
        a, b = y[k], y[k + 1]
        total += (t[k + 1] - t[k]) * (a * a + a * b + b * b) / 3.0
    return math.sqrt(total / (t[-1] - t[0]))


def sample(f: Callable[[float], float], t0: float, t1: float, n: int) -> tuple[np.ndarray, np.ndarray]:
    """``n + 1`` equidistant samples of ``f`` on [t0, t1]."""
    ts = np.linspace(t0, t1, n + 1)
    return ts, np.array([f(t) for t in ts])


def _trapz(y: np.ndarray, x: np.ndarray) -> float:
    return float(np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]) / 2.0))


def sampled_mean(ts: np.ndarray, ys: np.ndarray) -> float:
    """Average of samples by the trapezoidal rule (numerical route)."""
    return _trapz(ys, ts) / (ts[-1] - ts[0])


def sampled_rms(ts: np.ndarray, ys: np.ndarray) -> float:
    """RMS of samples by the trapezoidal rule (numerical route)."""
    return math.sqrt(_trapz(ys * ys, ts) / (ts[-1] - ts[0]))


def assert_close(name: str, a: float, b: float, rel: float, abs_tol: float = 0.0) -> None:
    """Self-check of two independent routes inside an oracle; raises on disagreement."""
    if not (abs(a - b) <= max(abs_tol, rel * abs(b))):
        raise AssertionError(f"self-check {name}: {a!r} vs {b!r} (rel {rel}, abs {abs_tol})")


# ---------------------------------------------------------------------------------------------
# Linear circuit modes
# ---------------------------------------------------------------------------------------------


def expm(a: np.ndarray) -> np.ndarray:
    """Matrix exponential by scaling and squaring of a degree-24 Taylor series.

    The argument is scaled to a norm below 0.25, where the truncated series is exact to far
    below double rounding (0.25^25/25! ≈ 1e-40); squaring back loses only a few ulps for the
    small, well-conditioned matrices of the circuit modes used here.
    """
    a = np.asarray(a, dtype=float)
    norm = np.linalg.norm(a, ord=np.inf)
    s = max(0, int(math.ceil(math.log2(norm / 0.25)))) if norm > 0.25 else 0
    x = a / (2.0**s)
    term = np.eye(a.shape[0])
    result = np.eye(a.shape[0])
    for k in range(1, 25):
        term = term @ x / k
        result = result + term
    for _ in range(s):
        result = result @ result
    return result


def affine_step(a: np.ndarray, b: np.ndarray, x: np.ndarray, tau: float) -> np.ndarray:
    """Exact solution of x' = A·x + b after time tau (augmented-matrix exponential)."""
    n = len(x)
    m = np.zeros((n + 1, n + 1))
    m[:n, :n] = a * tau
    m[:n, n] = b * tau
    e = expm(m)
    return e[:n, :n] @ x + e[:n, n]


class PiecewiseLti:
    """Switched linear circuit with exact integration between events.

    The user supplies:

    - ``rhs(mode, drive)`` → (A, b): the linear mode x' = A·x + b for a discrete ``mode``
      (e.g. the rectifier state) and the bridge ``drive`` (+1 or −1 for the half period).
    - ``guard(mode, drive, x)`` → float: an event function; the mode ends where it crosses zero
      from the sign it had at the mode start (e.g. the rectifier current reaching zero).
    - ``next_mode(mode, drive, x)`` → mode: the mode to continue in at an event or at the start
      of a half period (it must also accept the current mode and keep it when it is still
      consistent).

    Events are located by bisection on the exact solution to ``1e-14`` of the half period.
    """

    def __init__(self, rhs, guard, next_mode, half_period: float, max_events: int = 50):
        self.rhs = rhs
        self.guard = guard
        self.next_mode = next_mode
        self.t_half = half_period
        self.max_events = max_events

    def half_period(self, x0: np.ndarray, mode0, drive: int, record: bool = False, n_rec: int = 0):
        """Integrates one half period with the bridge at ``drive``.

        Returns (x_end, mode_end, pieces) where pieces is a list of (t_start, t_end, mode, x_start)
        when ``record`` is true (for post-processing).
        """
        t, x = 0.0, np.array(x0, dtype=float)
        mode = self.next_mode(mode0, drive, x)
        pieces = []
        for _ in range(self.max_events):
            a, b = self.rhs(mode, drive)
            g0 = self.guard(mode, drive, x)
            t_left = self.t_half - t
            x_end = affine_step(a, b, x, t_left)
            # Scan the interval for a sign change of the guard (the guard is smooth inside a
            # mode; 64 sub-steps resolve every crossing of the resonant waveforms used here).
            n_scan = 64
            hit = None
            prev_tau = 0.0
            for j in range(1, n_scan + 1):
                tau = t_left * j / n_scan
                g = self.guard(mode, drive, affine_step(a, b, x, tau))
                if g0 == 0.0:
                    g0 = g
                    prev_tau = tau
                    continue
                if (g0 > 0 and g < 0) or (g0 < 0 and g > 0):
                    hit = (prev_tau, tau)
                    break
                prev_tau = tau
            if hit is None:
                if record:
                    pieces.append((t, self.t_half, mode, x.copy()))
                return x_end, mode, pieces
            lo, hi = hit
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                g = self.guard(mode, drive, affine_step(a, b, x, mid))
                if (g0 > 0 and g > 0) or (g0 < 0 and g < 0):
                    lo = mid
                else:
                    hi = mid
                if hi - lo < 1e-14 * self.t_half:
                    break
            tau = hi
            x_ev = affine_step(a, b, x, tau)
            if record:
                pieces.append((t, t + tau, mode, x.copy()))
            t += tau
            x = x_ev
            new = self.next_mode(mode, drive, x)
            if new == mode:
                # Grazing contact: step a tiny bit further in the same mode.
                x = affine_step(a, b, x, 1e-12 * self.t_half)
                t += 1e-12 * self.t_half
            mode = new
        raise RuntimeError("too many events in one half period")

    def shoot(self, x0: np.ndarray, mode0=None, tol: float = 1e-12, max_iter: int = 60):
        """Half-wave symmetric periodic steady state: x(T/2) = −x(0) by Newton iteration.

        The Jacobian is formed by central finite differences (step 1e-7 of the state scale).
        Returns the converged x0.
        """
        x = np.array(x0, dtype=float)
        scale = np.maximum(np.abs(x), 1.0)

        def resid(z):
            z_end, _, _ = self.half_period(z, mode0, +1)
            return z_end + z

        for _ in range(max_iter):
            r = resid(x)
            if np.max(np.abs(r) / scale) < tol:
                return x
            jac = np.zeros((len(x), len(x)))
            for j in range(len(x)):
                h = 1e-7 * scale[j]
                xp, xm = x.copy(), x.copy()
                xp[j] += h
                xm[j] -= h
                jac[:, j] = (resid(xp) - resid(xm)) / (2 * h)
            dx = np.linalg.solve(jac, -r)
            # Damped step: never move a state by more than its scale in one iteration.
            lim = np.max(np.abs(dx) / scale)
            if lim > 1.0:
                dx = dx / lim
            x = x + dx
        raise RuntimeError(f"shooting did not converge, residual {np.max(np.abs(resid(x)))}")


# ---------------------------------------------------------------------------------------------
# Comparison with case.json files
# ---------------------------------------------------------------------------------------------


def load_case(case_id: str) -> dict:
    """Loads ``tests/reference/<case_id>/case.json``."""
    return oracle_common.load_case(case_id)


def check_cases(results: dict[str, dict], rel_tol: float, abs_tol: float) -> int:
    """Compares each oracle result (keyed by case id) with its case.json; prints a report.

    Returns 0 if every expected value of every case agrees, 1 otherwise.
    """
    code = 0
    for case_id, computed in results.items():
        case = load_case(case_id)
        if case.get("expect_error"):
            ok = computed.get("error") is not None
            print(f"oracle {case_id}")
            print(f"  {'ok  ' if ok else 'FAIL'} expected an error: {computed.get('error')}")
            code |= 0 if ok else 1
            continue
        lines = oracle_common.compare(case, computed, rel_tol, abs_tol)
        code |= oracle_common.report(case_id, lines)
    return code
