# Dual active bridge, single phase shift, matched voltages

Status **`active`** (V23-AI-01; was pending) until V23-CORE-03 (#235) and V23-AI-01: proposed tool `dab_losses`,
interface and sign conventions in [`../README.md`](../README.md).
Oracle: [`tests/oracle/v23_dab.py`](../../../oracle/v23_dab.py).

## Expected tool call

`dab_losses` with `v_in` = 800 V, `v_out` = 400 V, `n` = 2 (N_p/N_s, so n·V_out = 800 V:
voltage ratio d = n·V_2/V_1 = 1), `l_s` = 60 µH (referred to the primary), `phase_shift` = π/6
(secondary lags, power to the secondary), `f_sw` = 100 kHz, `primary_device` R_DS(on) = 25 mΩ,
`secondary_device` R_DS(on) = 50 mΩ (no temperature coefficient), `t_j` = 25 °C.

## Model and source

Both bridges produce ±V square waves at 50 % duty without dead time; the secondary bridge
(referred: ±n·V_2) lags by φ. The inductor current is piecewise linear in θ = ωt.
Kheraluwala, Gascoigne, Divan, Baumann, IEEE Trans. Ind. Appl. 28(6), 1992:
P = n·V₁·V₂·φ·(π − |φ|)/(2π²·f·L). Switching currents (Krismer, PhD thesis ETH Zürich 2010,
ch. 2; restated with X = ωL):

- primary bridge steps to +V₁ at θ = 0: i(0) = −(V₁·π − n·V₂·(π − 2|φ|))/(2X);
- secondary bridge steps to +n·V₂ at θ = φ: i(φ) = i_s = (n·V₂·π − V₁·(π − 2|φ|))/(2X).

The primary switches turning on at θ = 0 carry i(0) drain → source (ZVS if ≤ 0); the secondary
switches carry −n·i_L drain → source, so the ones turning on at θ = φ have −n·i_s (ZVS if
≤ 0). Each switch conducts for half the period: I_rms,switch = I_L,rms/√2, conduction loss
I_L,rms²·R/2 (secondary: (n·I_L,rms)²·R/2), signed average ±P/(2V).

## Derivation

X = 2π·100 kHz·60 µH = 37.699 Ω.

1. P = 800·800·(π/6)(5π/6)/(2π²·100e3·60e-6) = 640000·(5/36)/12 = **7407.407 W**;
   I_in = P/V₁ = **9.259259 A**, I_out = P/V₂ = **18.518519 A**.
2. i(0) = −(800π − 800·2π/3)/(2X) = −(800π/3)/75.398 = **−11.111111 A**; i_s = **+11.111111 A**
   (d = 1: the current is flat at 11.11 A between φ and π).
3. RMS over [0, π]: i(0) → i_s over φ = π/6, then constant 11.111 A:
   I² = [(1/6)·(a² + ab + b²)/3 + (5/6)·b²] with a = −b: (1/6)(123.457/3) + (5/6)(123.457) =
   109.739 A², **I_L,rms = 10.475656 A**, peak **11.111111 A**, transformer secondary RMS
   n·I_L,rms = **20.951312 A**.
4. Primary switches (all four alike): I_avg = P/(2V₁) = **4.629630 A**, I_rms = **7.407407 A**,
   `i_on_a` = **−11.111111 A** (ZVS), `i_off_a` = **+11.111111 A**, conduction
   109.739/2·0.025 = **1.371742 W**.
5. Secondary switches: I_avg = −P/(2V₂) = **−9.259259 A** (rectifying), I_rms = **14.814815 A**,
   `i_on_a` = −n·i_s = **−22.222222 A** (ZVS), `i_off_a` = **+22.222222 A**, conduction
   4·109.739/2·0.05 = **10.973937 W**.

## Oracle route

The two square-wave voltages are integrated exactly per cell of a 4·10⁵-point grid (their
antiderivative is a triangle wave), the half-wave condition i(π) = −i(0) fixes the constant;
power by the midpoint rule of v_p·i, RMS exact per cell, i_s by the exact integral up to the
off-grid edge. Agreement: power 1e-8, currents 1e-9.

## Tolerance

`rel_tol` 1e-9 (closed form).
