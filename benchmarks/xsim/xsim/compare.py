"""Error metrics between a tool result and the reference on the case grid."""

from __future__ import annotations

import numpy as np


# Tools that are compared with the consensus but never part of it: GeckoCIRCUITS has a fixed time step
# and no error control, so its step error would be booked to the other tools (with one more tool in the
# run the median is the mean of the two).
NO_CONSENSUS = {"geckocircuits"}


def max_rel_error(y, ref) -> float:
    """max_k |y_k - ref_k| / max_k |ref_k| over the grid points where both are finite (1)."""
    y = np.asarray(y, dtype=float)
    ref = np.asarray(ref, dtype=float)
    ok = np.isfinite(y) & np.isfinite(ref)
    scale = np.max(np.abs(ref[ok])) if ok.any() else 0.0
    if not ok.any() or scale < 1e-12:
        return float("nan")
    return float(np.max(np.abs(y[ok] - ref[ok])) / scale)


def consensus(results: dict, probe: str, exclude: str | None):
    """Point-wise median of every successful tool except `exclude` and `NO_CONSENSUS` (None if no
    other tool ran)."""
    rows = [np.asarray(r.samples[probe], dtype=float) for name, r in results.items()
            if name != exclude and name not in NO_CONSENSUS and r.error is None]
    if not rows:
        return None
    stack = np.vstack(rows)
    out = np.full(stack.shape[1], np.nan)
    ok = np.isfinite(stack).any(axis=0)
    out[ok] = np.nanmedian(stack[:, ok], axis=0)
    return out


def evaluate(case, results: dict, analytic: dict | None) -> dict:
    """{tool: {probe: error}} and the reference kind used for each tool."""
    out = {}
    for name, r in results.items():
        if r.error is not None:
            continue
        errs = {}
        for p in case.probes:
            n = p["name"]
            ref = analytic[n] if analytic is not None else consensus(results, n, exclude=name)
            errs[n] = float("nan") if ref is None else max_rel_error(r.samples[n], ref)
        out[name] = errs
    return out


def measure(case, samples, check) -> float:
    """Value of one explicit check from a tool's samples on the case grid: `value` at `t`, or
    `mean` / `peak_to_peak` / `max` / `min` over the grid points in [t_from, t_to]."""
    y = np.asarray(samples[check["probe"]], dtype=float)
    g = case.grid
    if check["kind"] == "value":
        return float(np.interp(check["t"], g, y))
    sel = (g >= check["t_from"] - 1e-15) & (g <= check["t_to"] + 1e-15) & np.isfinite(y)
    w = y[sel]
    if w.size == 0:
        return float("nan")
    return float({"mean": np.mean, "max": np.max, "min": np.min, "peak_to_peak": np.ptp}[check["kind"]](w))
