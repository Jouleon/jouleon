# Bidirectional CLL (LLC tank), first-harmonic approximation

Status **`pending`** until V23-CORE-06 (#238) and V23-AI-01: proposed tool
`bidirectional_cll_losses` (simulation mode 1), interface in [`../README.md`](../README.md).
Oracle: [`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py) (models in
`v23_resonant_lib.py`).

## Expected tool call

`bidirectional_cll_losses` with `v_in` = 450 V, `v_out` = 30 V, `n` = 12.5, `c_s` = 7.5 nF,
`l_s` = 172 µH, `l_p` = 172 µH (tank of A. Hillers, D. Christen, J. Biela, "Design of a Highly
Efficient Bidirectional Isolated LLC Resonant Converter", EPE-PEMC 2012, DOI
10.1109/EPEPEMC.2012.6397282), `f_sw` = 150 kHz, `primary_device` R_DS(on) = 50 mΩ,
`secondary_device` R_DS(on) = 4 mΩ (both generic, no temperature coefficient), `t_j` = 25 °C.
Forward direction (primary bridge inverts, secondary bridge rectifies synchronously).

## Model and source

FHA (Steigerwald, IEEE Trans. Power Electron. 3(2), 1988; LLC form as in the LLC design
literature): the bridge voltage is replaced by its fundamental (4/π)·V_in, the rectifier
with the constant V_out by R_ac = 8·n²·R_L/π² (R_L = V_out/I_out), whose input fundamental is
(4/π)·n·V_out in phase with the current. With k = L_p/L_s, f_r = 1/(2π√(L_s·C_s)),
f_n = f/f_r, Q = √(L_s/C_s)/R_ac:

M = n·V_out/V_in = 1/|1 + (1/k)(1 − 1/f_n²) + j·Q·(f_n − 1/f_n)|.

V_in, V_out and f_sw are given (the stub's frequency control), so M is known and the equation
is solved for Q, i.e. for the load. Currents: the rectifier-input fundamental
I_load = (4/π)·n·V_out/R_ac (amplitude), the magnetizing current
(4/π)·n·V_out/(ω·L_p) lagging by 90°, the tank current their phasor sum. The switching current
of a primary switch is the tank current at the instant the bridge voltage steps up (phase of
the input fundamental); ZVS ⇔ negative. Switch RMS = tank RMS/√2.

## Derivation

1. f_r = **140128.11 Hz**, k = 1, f_n = 1.070449, Z₀ = 151.4376 Ω, M = 12.5·30/450 = 0.833333.
2. a = 1 + (1 − 1/f_n²) = 1.127292, b = f_n − 1/f_n = 0.136256:
   (Q·b)² = 1/M² − a² = 0.169213, **Q = 3.018824**, R_ac = Z₀/Q = 50.1644 Ω,
   R_L = π²·R_ac/(8n²) = 0.396082 Ω.
3. P = V_out²/R_L = **2272.254 W**, I_out = **75.741812 A**, I_in = P/V_in = **5.049454 A**.
4. Rectifier-input fundamental (4/π)·n·V_out = (4/π)·375 V = 477.465 V amplitude,
   I_load = 477.465/50.1644 = 9.51800 A (RMS 6.73024 A), magnetizing
   477.465/(2π·150e3·172e-6) = 2.94538 A (RMS **2.082700 A**), tank RMS √(6.73024² + 2.0827²) = **7.045124 A**, transformer
   secondary RMS n·6.73024 = **84.128001 A**.
5. Primary switches: I_rms = **4.981655 A**, `i_on_a` = **−6.029615 A** (ZVS; the tank current
   lags the bridge fundamental by 37.24°), conduction 7.045124²/2·0.05 = **1.240844 W**.
   Secondary switches: I_rms = 84.128/√2 = **59.487480 A**, conduction **14.155041 W**.

## FHA versus the exact circuit (why this is labelled an approximation)

The exact ideal circuit at the same point (case `bidirectional-cll-time-domain`) delivers
**1421.48 W**: FHA is **+60 %** high in power (tank RMS +41 %). With V_in, V_out and f_sw
fixed, the load follows from a small gain difference: (f/P)·dP/df = −26 (FHA) and −46 (exact),
so a gain or frequency error of 0.1 % moves the power by 3–5 %. The case therefore checks the
FHA formulas only; the physics check is the time-domain case. See the V23-VER-02 report for
the consequence for the template's default operating point.

## Oracle route

FHA closed form with the input fundamental reconstructed from the phasors (|V_in,ac| must equal
(4/π)·V_in to 1e-12) and a cross-model check: the CLLC FHA with a vanishing secondary tank
gives the same power (1e-6).

## Tolerance

`rel_tol` 1e-9 (closed form).
