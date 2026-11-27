"""Shared helpers for the Jouleon Python oracles.

An oracle recomputes the expected values of a reference case from first principles and compares
them with the numbers stored in the case's ``case.json``. It never imports or runs Jouleon.

Only the standard library is used here, so every oracle can rely on this module.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

#: Repository root (tests/oracle/ -> ../..).
REPO_ROOT = Path(__file__).resolve().parents[2]
#: Folder with the reference cases.
REFERENCE_DIR = REPO_ROOT / "tests" / "reference"


def load_case(case_id: str) -> dict:
    """Loads ``tests/reference/<case_id>/case.json``."""
    path = REFERENCE_DIR / case_id / "case.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def json_pointer(doc, pointer: str):
    """Resolves an RFC 6901 JSON pointer such as ``/high_side/t_j_c`` in ``doc``."""
    if pointer == "":
        return doc
    if not pointer.startswith("/"):
        raise ValueError(f"invalid JSON pointer: {pointer!r}")
    node = doc
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def compare(case: dict, computed: dict, rel_tol: float, abs_tol: float) -> list[str]:
    """Compares the oracle result ``computed`` with every ``expected`` entry of ``case``.

    ``computed`` has the same shape as the tool result, so the case's JSON pointers apply to it.
    The oracle's own tolerances are used, not the case's: the case tolerances budget for
    Jouleon's iterative solver, while oracle and case are both closed form and must agree to
    floating-point accuracy. Pass rule as in the Rust runner:
    ``|got - want| <= max(abs_tol, rel_tol * |want|)``.

    Returns one report line per entry; failed lines start with ``FAIL``.
    """
    lines = []
    for entry in case["expected"]:
        pointer = entry["path"]
        want = float(entry["value"])
        try:
            got = float(json_pointer(computed, pointer))
        except (KeyError, IndexError, TypeError, ValueError):
            lines.append(f"FAIL {pointer}: oracle computes no value here")
            continue
        allowed = max(abs_tol, rel_tol * abs(want))
        dev = abs(got - want)
        ok = math.isfinite(got) and dev <= allowed
        rel = dev / abs(want) if want != 0 else float("nan")
        lines.append(
            f"{'ok  ' if ok else 'FAIL'} {pointer}: oracle {got:.15g}, case {want:.15g}, "
            f"|d| = {dev:.3e} (rel {rel:.3e}, allowed {allowed:.3e})"
        )
    return lines


def report(case_id: str, lines: list[str]) -> int:
    """Prints the comparison and returns the process exit code (0 pass, 1 mismatch)."""
    failed = [line for line in lines if line.startswith("FAIL")]
    print(f"oracle {case_id}")
    for line in lines:
        print(f"  {line}")
    print(f"{'FAILED' if failed else 'passed'}: {len(lines) - len(failed)}/{len(lines)} values agree")
    return 1 if failed else 0


def main_exit(code: int) -> None:
    """Exits with ``code``; kept separate so oracles stay importable for tests."""
    sys.exit(code)
