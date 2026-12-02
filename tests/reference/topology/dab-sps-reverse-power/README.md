# Dual active bridge, reverse power flow (φ < 0)

Status **`active`** (V23-AI-01; was pending) until V23-CORE-03 (#235) and V23-AI-01 (proposed tool `dab_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_dab.py`](../../../oracle/v23_dab.py).

## Expected tool call

As `dab-sps-matched` with `v_out` = 300 V (n·V₂ = 600 V) and `phase_shift` = −π/4 (the
secondary bridge leads: power from the secondary to the primary side).

## Derivation

1. P = 800·600·(−π/4)(3π/4)/(2π²·6) = 480000·(−3/16)/12 = **−7500 W**; I_in = **−9.375 A**,
   I_out = **−25 A** (both signed in the forward direction).
2. i(0) = −(800π − 600·π/2)/(2X) = −500π/75.398 = **−20.833333 A** (primary ZVS).
3. For φ < 0 the secondary bridge steps up at θ = −|φ| and down at θ = π − |φ|; over [0, π]:
   −20.833 A → i(3π/4) = −20.833 + 200·(3π/4)/37.699 = **−8.333333 A** = −i_s with
   i_s = (600π − 800·π/2)/(2X) = +8.333333 A, then → +20.833 A at π (half-wave symmetry).
   The secondary switches that turn on at the step-up carry −n·i(−|φ|) = −n·i_s =
   **−16.666667 A** (ZVS).
4. I_L,rms² = [(3/4)(434.03 + 173.61 + 69.44) + (1/4)(69.44 − 173.61 + 434.03)]/3 =
   196.759 A², **I_L,rms = 14.027090 A**, peak **20.833333 A**, secondary RMS **28.054180 A**.
5. Primary switches: I_avg = P/(2V₁) = **−4.6875 A**, I_rms **9.918651 A**, on **−20.833333 A**,
   off **+20.833333 A**, conduction **2.459491 W**. Secondary switches: I_avg = −P/(2V₂) =
   **+12.5 A** (now inverting), I_rms **19.837301 A**, on **−16.666667 A**, off **+16.666667 A**,
   conduction **19.675926 W**.

## Tolerance

`rel_tol` 1e-9 (closed form). Checks that the model keeps the sign of φ in P and in the
averages and uses |φ| in the switching-current formulas.
