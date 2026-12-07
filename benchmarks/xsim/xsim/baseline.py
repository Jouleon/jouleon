"""Performance regression check of the Jouleon kernel against a stored results.json.

The baseline is a `results.json` of an earlier run on the same machine class (for the GitHub runner:
`baselines/ubuntu-latest.json`). Only the Jouleon wall time (`timings.total_wall_s`) is judged.

Noise handling: a case is a regression only if
    current > factor * baseline   AND   current - baseline > min_delta_s
and cases where both times are below `floor_s` are not judged at all (process start and timer
noise dominate there). Defaults: factor 1.5, floor 20 ms, min_delta 10 ms.
Cases missing in the baseline (new cases), cases that errored on either side and cases that are
not in the current run are listed as `skipped`, never as failures.
"""

from __future__ import annotations

import json
from pathlib import Path

TOOL = "jouleon"
DEFAULT_FACTOR = 1.5
DEFAULT_FLOOR_S = 0.020
DEFAULT_MIN_DELTA_S = 0.010


def load(path: Path) -> dict:
    data = json.loads(Path(path).read_text())
    if "cases" not in data:
        raise ValueError(f"{path}: not a results.json (no 'cases')")
    return data


def _time(row: dict) -> tuple[float | None, str | None]:
    tr = row.get("tools", {}).get(TOOL)
    if tr is None:
        return None, "jouleon not run"
    if tr.get("error"):
        return None, "jouleon error"
    t = tr.get("timings", {}).get("total_wall_s")
    return (float(t), None) if t is not None else (None, "no timing")


def compare(baseline: dict, rows: list, factor: float = DEFAULT_FACTOR,
            floor_s: float = DEFAULT_FLOOR_S, min_delta_s: float = DEFAULT_MIN_DELTA_S) -> list[dict]:
    """One entry per current case: id, base_s, now_s, ratio, status in
    regression | improvement | ok | noise | skipped, and a note."""
    base_rows = {r["id"]: r for r in baseline["cases"]}
    out = []
    for r in rows:
        now, why_now = _time(r)
        b = base_rows.get(r["id"])
        entry = {"id": r["id"], "base_s": None, "now_s": now, "ratio": None, "status": "skipped", "note": ""}
        if b is None:
            entry["note"] = "not in baseline"
        else:
            base, why_base = _time(b)
            entry["base_s"] = base
            if why_now or why_base:
                entry["note"] = why_now or f"baseline: {why_base}"
            else:
                entry["ratio"] = now / base if base > 0 else float("inf")
                if now < floor_s and base < floor_s:
                    entry["status"] = "noise"
                    entry["note"] = f"both below {floor_s * 1e3:.0f} ms floor"
                elif now > factor * base and now - base > min_delta_s:
                    entry["status"] = "regression"
                elif now * factor < base and base - now > min_delta_s:
                    entry["status"] = "improvement"
                else:
                    entry["status"] = "ok"
        out.append(entry)
    return out


def _fmt(x) -> str:
    if x is None:
        return "–"
    return f"{x * 1e3:.1f} ms" if x < 1.0 else f"{x:.2f} s"


def table(entries: list[dict], factor: float) -> str:
    lines = [f"Jouleon wall time vs. baseline (regression: > {factor:g}x and > noise slack)", "",
             "| Case | Baseline | Now | Ratio | Status |", "|---|---|---|---|---|"]
    for e in entries:
        ratio = "–" if e["ratio"] is None else f"{e['ratio']:.2f}x"
        status = e["status"].upper() if e["status"] == "regression" else e["status"]
        note = f" ({e['note']})" if e["note"] else ""
        lines.append(f"| {e['id']} | {_fmt(e['base_s'])} | {_fmt(e['now_s'])} | {ratio} | {status}{note} |")
    return "\n".join(lines)


def failures(entries: list[dict], factor: float) -> list[str]:
    return [f"{e['id']}: jouleon {_fmt(e['now_s'])} vs. baseline {_fmt(e['base_s'])} "
            f"({e['ratio']:.2f}x > {factor:g}x)" for e in entries if e["status"] == "regression"]
