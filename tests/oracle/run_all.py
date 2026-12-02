#!/usr/bin/env python3
"""Runs every Python oracle and exits non-zero if any of them fails.

Oracles are the ``*.py`` scripts in ``tests/oracle/`` (except the helpers listed below) and every
``tests/reference/**/oracle.py``. Each one exits 0 when its numbers agree with its case.json.

Usage: python3 tests/oracle/run_all.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HELPERS = {"oracle_common.py", "run_all.py", "v23_common.py", "v23_resonant_lib.py"}


def oracles() -> list[Path]:
    own = sorted(p for p in HERE.glob("*.py") if p.name not in HELPERS)
    per_case = sorted((HERE.parent / "reference").rglob("oracle.py"))
    return own + per_case


def versions() -> str:
    """NumPy and SciPy versions of the interpreter that runs the oracles (for the record)."""
    out = []
    for name in ("numpy", "scipy"):
        try:
            out.append(f"{name} {__import__(name).__version__}")
        except ImportError:
            out.append(f"{name} missing")
    return ", ".join(out)


def main() -> int:
    failed = []
    scripts = oracles()
    print(f"python {sys.version.split()[0]} ({sys.implementation.name}), {versions()}", flush=True)
    for script in scripts:
        rel = script.relative_to(HERE.parents[1])
        print(f"==> {rel}", flush=True)
        if subprocess.run([sys.executable, str(script)], check=False).returncode != 0:
            failed.append(rel)
    print()
    if failed:
        print(f"{len(failed)} of {len(scripts)} oracles failed:")
        for rel in failed:
            print(f"  {rel}")
        return 1
    print(f"all {len(scripts)} oracles passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
