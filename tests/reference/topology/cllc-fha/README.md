# CLLC, first-harmonic approximation (template tank)

Status **`pending`** until V23-CORE-06 (#238) and V23-AI-01: proposed tool `cllc_losses`
(simulation mode 1), interface in [`../README.md`](../README.md). Oracle:
[`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py).

## Expected tool call

`cllc_losses` with `v_in` = 400 V, `v_out` = 380 V, `n` = 1, `l_r1` = 30 µH, `c_r1` = 37.5 nF,
`l_r2` = 30 µH, `c_r2` = 37.5 nF (secondary side, stub), `l_m` = 150 µH, `f_sw` = 162 kHz,
`primary_device` / `secondary_device` R_DS(on) = 50 mΩ (generic), `t_j` = 25 °C.

## Model and source

FHA as in `bidirectional-cll-fha` (Steigerwald 1988), with the T network of the CLLC: series
branch Z₁ = j(ωL_r1 − 1/(ωC_r1)), shunt jωL_m, secondary branch
Z₂ = j(ω·n²L_r2 − n²/(ωC_r2)) + R_ac, R_ac = 8n²R_L/π². With V_in, V_out and f_sw fixed,
R_ac follows from |H(R_ac)| = M = n·V_out/V_in, where
H = Z_p/(Z₁ + Z_p)·R_ac/Z₂ and Z_p = jωL_m ∥ Z₂ (unique root, bracketed on a log grid and
bisected to 1e-15).

## Derivation

1. f_r = 1/(2π√(L_r1·C_r1)) = **150052.72 Hz**, f_n = 1.079621; ωL_r1 − 1/(ωC_r1) = 4.3379 Ω
   (both branches), ωL_m = 152.681 Ω, M = 0.95.
2. |H| = 0.95 gives R_ac = 39.1934 Ω, R_L = π²·R_ac/8 = 48.3529 Ω, **P = 380²/R_L =
   2986.379 W**, I_out = **7.858891 A**, I_in = **7.465946 A**.
3. Secondary branch current amplitude (4/π)·380/39.1934 = 12.34472 A (RMS 8.729033 A,
   in phase with the rectifier-input fundamental): **secondary tank RMS 8.729033 A**;
   magnetizing current from the shunt voltage I₂·Z₂: **RMS 2.254429 A**; primary tank
   I₁ = I₂ + I_m: **RMS 9.252469 A**, lagging the bridge fundamental by 26.33°.
4. Primary switches: I_rms = **6.542483 A**, `i_on_a` = **−5.803667 A** (ZVS), conduction
   9.252469²/2·0.05 = **2.140204 W**. Secondary switches: I_rms = **6.172358 A**, conduction
   **1.904900 W**.

## FHA versus the exact circuit

The exact ideal circuit at the same point (`cllc-time-domain`) delivers **1721.53 W**: FHA is
**+73 %** high ((f/P)·dP/df = −20 for FHA, −33 exact). The case checks the FHA formulas only.

## Tolerance

`rel_tol` 1e-6 (`f_r_hz` 1e-9). The expected values rest on the root R_ac of |H(R_ac)| = M,
bisected to 1e-15 in the oracle. The gain is flat in R_ac here (d ln|H|/d ln R_ac = 0.0455), so
a model whose root finder stops at a residual ε in |H| is off by 22·ε in R_ac and P; 1e-6
accepts stop criteria down to ε ≈ 4e-8 and still separates FHA from the exact power by a
factor of 7·10⁵.
