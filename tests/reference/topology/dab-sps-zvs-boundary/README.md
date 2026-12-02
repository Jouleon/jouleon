# Dual active bridge exactly at the secondary ZVS boundary

Status **`active`** (tool `dab_losses`, V23-AI-01; model V23-CORE-03, #235). Written in the
physics review V23-VER-02 part 2 (#239). Oracle:
[`tests/oracle/v23_dab.py`](../../../oracle/v23_dab.py).

## Expected tool call

As `dab-sps-light-load-zvs-loss` (800 V / 300 V, n = 2, L_s = 60 µH, 100 kHz, same devices)
with `phase_shift` = π/8 instead of π/12.

## Model and source

Formulas of `dab-sps-matched` (Kheraluwala, Gascoigne, Divan, Baumann, IEEE Trans. Ind.
Appl. 28(6), 1992; switching currents as Krismer, PhD thesis ETH Zürich 2010, ch. 2). The
secondary bridge switches at zero voltage when the inductor current at its step-up instant is
≥ 0, i.e. n·V₂·π ≥ V₁·(π − 2|φ|): |φ| ≥ (π/2)·(1 − d) with d = n·V₂/V₁ (Kheraluwala et al.
1992, soft-switching boundary). With d = 0.75 the boundary is φ = π/8 exactly, where the
secondary legs commutate zero current.

## Derivation

X = ωL = 37.699 Ω, φ = π/8.

1. P = 800·600·(π/8)(7π/8)/(2π²·100e3·60e-6) = 480000·(7/64)/12 = **4375 W**,
   I_in = P/V₁ = **5.46875 A**, I_out = P/V₂ = **14.583333 A**.
2. i(0) = −(800π − 600·(3π/4))/(2X) = −(350π)/75.398 = **−14.583333 A** (primary ZVS; the
   complementary primary switch turns off at **+14.583333 A**).
3. i_s = (600π − 800·(3π/4))/(2X) = **0**: the secondary legs commutate 0 A, so
   `i_on_a` = `i_off_a` = **0** and the switching loss of all four secondary switches is
   **0 W** for any energy model (E ∝ I).
4. Waveform over [0, π]: −14.5833 A → 0 over π/8, then 0 → +14.5833 A over 7π/8 (one
   straight line through zero in each interval). I_L,rms² = i(0)²/3 = 70.891 A²,
   **I_L,rms = 8.419691 A**, peak **14.583333 A**, secondary RMS n·I_L,rms = **16.839383 A**.
5. Primary switches: I_avg = P/(2V₁) = **2.734375 A**, I_rms = **5.953621 A**, conduction
   70.891/2·0.025 = **0.886140 W**. Secondary switches: I_avg = −P/(2V₂) = **−7.291667 A**,
   I_rms = **11.907242 A**, conduction 4·70.891/2·0.05 = **7.089120 W**.

## Tolerance

`rel_tol` 1e-9 (closed form); the zero currents and switching losses `abs_tol` 1e-9 (A, W):
i_s is a difference of two terms of 600 V/(4·f·L) = 25 A, so its rounding is about 1e-14 A.
The case fails a model that puts the boundary elsewhere (e.g. takes it from the primary
side, or uses the voltage ratio without the turns ratio) or charges a switching energy that
does not vanish with the commutated current.
