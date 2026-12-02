# Dual active bridge: voltage mismatch at small phase shift, secondary bridge loses ZVS

Status **`active`** (V23-AI-01; was pending) until V23-CORE-03 (#235) and V23-AI-01 (proposed tool `dab_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_dab.py`](../../../oracle/v23_dab.py).

## Expected tool call

As `dab-sps-matched` with `v_out` = 300 V (n·V₂ = 600 V, d = 0.75) and `phase_shift` = π/12.

## Derivation

Formulas of `dab-sps-matched` (Kheraluwala 1992, Krismer 2010), X = 37.699 Ω, φ = π/12:

1. P = 800·600·(π/12)(11π/12)/(2π²·6) = 480000·(11/144)/12 = **3055.556 W**,
   I_in = **3.819444 A**, I_out = **10.185185 A**.
2. i(0) = −(800π − 600·(5π/6))/(2X) = −300π/75.398 = **−12.5 A** (primary ZVS).
3. i_s = (600π − 800·(5π/6))/(2X) = −(200π/3)/75.398 = **−2.777778 A**: the current is
   still negative when the secondary bridge steps up, so the secondary switches that turn on
   carry −n·i_s = **+5.555556 A** drain → source: **hard turn-on (no ZVS)**. ZVS of the secondary
   needs n·V₂·π ≥ V₁·(π − 2φ), i.e. φ ≥ (π/2)(1 − n·V₂/V₁) = π/8 here.
4. Waveform over [0, π]: −12.5 A → −2.7778 A over π/12 (slope (V₁ + nV₂)/X), then
   −2.7778 A → +12.5 A over 11π/12 (slope (V₁ − nV₂)/X). I_L,rms² =
   [(1/12)(156.25 + 34.722 + 7.716) + (11/12)(7.716 − 34.722 + 156.25)]/3 = 45.010 A²,
   **I_L,rms = 6.708971 A**, peak **12.5 A**, secondary RMS **13.417941 A**.
5. Primary switches: I_avg **1.909722 A**, I_rms **4.743959 A**, on **−12.5 A**, off
   **+12.5 A**, conduction **0.562629 W**. Secondary switches: I_avg **−5.092593 A**,
   I_rms **9.487917 A**, on **+5.555556 A** (hard), off **−5.555556 A**, conduction
   **4.501029 W**.

## Tolerance

`rel_tol` 1e-9 (closed form). The case fails a model that reports ZVS from the power direction
or from the primary side only.
