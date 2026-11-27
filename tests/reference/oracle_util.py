"""Helpers for the per-case ``oracle.py`` scripts under ``tests/reference/``.

An oracle recomputes the expected values of its case independently (NumPy/SciPy, never Jouleon)
and compares them with the case's ``case.json``. Contract: exit code 0 when every expected value
agrees, 1 on a mismatch. Standard library only.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable


def load_case(oracle_file: str) -> dict:
    """Loads the ``case.json`` next to the given oracle script."""
    with (Path(oracle_file).resolve().parent / "case.json").open(encoding="utf-8") as f:
        return json.load(f)


def json_pointer(doc, pointer: str):
    """Resolves an RFC 6901 JSON pointer such as ``/devices/0/t_j_c``."""
    node = doc
    for token in pointer[1:].split("/") if pointer else []:
        token = token.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def compare(case: dict, computed: dict, rel_tol: float, abs_tol: float) -> list[str]:
    """Compares ``computed`` (shaped like the tool result) with every expected entry.

    Uses the oracle's tolerances, not the case's: the case tolerance budgets for Jouleon's
    numerics, the oracle must reproduce the stored closed-form value to rounding accuracy.
    Pass rule as in the Rust runner: ``|got - want| <= max(abs_tol, rel_tol * |want|)``.
    """
    lines = []
    for entry in case["expected"]:
        pointer, want = entry["path"], float(entry["value"])
        try:
            got = float(json_pointer(computed, pointer))
        except (KeyError, IndexError, TypeError, ValueError):
            lines.append(f"FAIL {pointer}: oracle computes no value here")
            continue
        allowed = max(abs_tol, rel_tol * abs(want))
        dev = abs(got - want)
        ok = math.isfinite(got) and dev <= allowed
        lines.append(
            f"{'ok  ' if ok else 'FAIL'} {pointer}: oracle {got:.15g}, case {want:.15g}, "
            f"|d| = {dev:.3e} (allowed {allowed:.3e})"
        )
    return lines


def run(
    oracle_file: str,
    compute: Callable[[dict], dict],
    rel_tol: float = 1e-9,
    abs_tol: float = 1e-12,
) -> None:
    """Runs ``compute(case["input"])``, prints the comparison and exits 0 (pass) or 1."""
    case = load_case(oracle_file)
    if case.get("expect_error"):
        try:
            compute(case["input"])
        except ValueError as e:
            print(f"oracle {case['id']}\n  ok   error as expected: {e}\npassed")
            sys.exit(0)
        print(f"oracle {case['id']}\n  FAIL the oracle finds a solution, the case expects an error")
        sys.exit(1)
    lines = compare(case, compute(case["input"]), rel_tol, abs_tol)
    failed = [line for line in lines if line.startswith("FAIL")]
    print(f"oracle {case['id']}")
    for line in lines:
        print(f"  {line}")
    print(f"{'FAILED' if failed else 'passed'}: {len(lines) - len(failed)}/{len(lines)} values agree")
    sys.exit(1 if failed else 0)


def bootstrap(oracle_file: str) -> None:
    """Puts ``tests/reference`` and the oracle's area folder on ``sys.path`` (for imports)."""
    here = Path(oracle_file).resolve().parent
    for p in (here.parent.parent, here.parent):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
