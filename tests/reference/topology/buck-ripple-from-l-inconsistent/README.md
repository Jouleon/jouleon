# Buck ripple: L and i_ripple both given and inconsistent

Status **`pending`** (BETA-CORE-01 #146 scope 2, BETA-AI-01 #149; `expect_error`).

Input of [`buck-ripple-from-l`](../buck-ripple-from-l/) plus `i_ripple = 4 A`. L = 15 µH gives
ΔI = (48 − 12)·0.25/(15 µH·200 kHz) = 3 A ≠ 4 A, so the tool must return an error ("Error on
inconsistent input (both given and different)", #146) instead of silently preferring one.
The case passes iff the tool fails. A consistent pair (L = 11.25 µH, i_ripple = 4 A) should be
accepted; the core decides the comparison tolerance (suggested rel 1e-9) and states it.

`oracle.py` (shared with the companion case) raises for the inconsistent pair.
