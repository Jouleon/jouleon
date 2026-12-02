# Bidirectional CLL, exact periodic steady state at the FHA point

Status **`pending`** until V23-CORE-06 (#238) and V23-AI-01: proposed tool
`periodic_steady_state` with `"template": "bidirectional_cll"` (simulation mode 3), the stub's
operating-point fields, `t_dead` = 0, `dt_max` = 7 ns and `ss_tol` = 1e-9 (options of the
existing tool). Devices are near-ideal (R_DS(on) = 1 µΩ); with the existing template
conventions they become `{ "r_on": 1e-6 }` per switch. Result paths are a proposal
([`../README.md`](../README.md)). Oracle:
[`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py).

## Circuit

Primary full bridge (±V_in square wave, 50 % duty, no dead time) → C_s → L_s → transformer
N_p:N_s = 12.5 with L_p across the primary → secondary full bridge (ideal synchronous
rectification) on V_out = 30 V. Tank of Hillers/Christen/Biela 2012 (L_s = L_p = 172 µH,
C_s = 7.5 nF), f_sw = 150 kHz (f_n = 1.0704), V_in = 450 V. Same point as
`bidirectional-cll-fha`.

## Exact model

States referred to the primary: x = [i_s (L_s), v_c (C_s), i_m (L_p)]. Per rectifier mode
r ∈ {+1, −1, 0}:

- r = ±1 (rectifier conducts, v_Lp = r·n·V_out): L_s·di_s/dt = v_ab − v_c − r·n·V_out,
  C_s·dv_c/dt = i_s, L_p·di_m/dt = r·n·V_out; the rectifier current n·(i_s − i_m) must keep
  the sign r;
- r = 0 (rectifier blocks, i_s = i_m): (L_s + L_p)·di_s/dt = v_ab − v_c while
  |L_p·(v_ab − v_c)/(L_s + L_p)| < n·V_out.

Each mode is linear (x' = A·x + b), solved exactly by the matrix exponential; the mode changes
(i_s = i_m in r = ±1, |v_Lp| = n·V_out in r = 0) are located on the exact solution by
bisection; the periodic steady state is found by Newton shooting on the half-wave symmetry
x(T/2) = −x(0) (residual < 1e-9).

## Results

| Quantity | Exact | FHA (`bidirectional-cll-fha`) |
|----------|-------|------------------------------|
| P_out | **1421.479 W** | 2272.254 W (+60 %) |
| I_out, I_in | **47.382621 A**, **3.158841 A** | 75.74 A, 5.05 A |
| tank RMS | **5.006470 A** | 7.0451 A |
| magnetizing RMS | **2.097930 A** | 2.0827 A |
| transformer secondary RMS | **52.550949 A** | 84.128 A |
| primary switch RMS, i_on | **3.540109 A**, **−5.723538 A** (ZVS) | 4.98 A, −6.03 A |
| secondary switch RMS | **37.159132 A** | 59.49 A |
| rectifier conduction | whole half period (mode r = −1 until 0.224 µs after the bridge edge, then r = +1) | – |
| f_r | **140128.11 Hz** | |

Initial state of the half period (bridge steps to +V_in): i_s = −5.723538 A, v_c = −701.965 V,
i_m = −3.144646 A. Power balance P_in = P_out to 1e-10 (lossless circuit).

## Oracle checks

(a) P_in = V_in·⟨i_in⟩ equals P_out = V_out·⟨i_out⟩ to 1e-10; (b) an independent fixed-step RK4
integration of the same circuit equations over one half period (4·10⁵ steps, event located
inside the step) from the shooting state returns −x(0) to 1e-6 of the state scale; (c) the
exact CLLC model with a vanishing secondary tank reproduces this power to 1e-4.

## Tolerance

`rel_tol` 1e-3 (`f_r_hz` 1e-9). With V_in, V_out and f_sw fixed the power is very sensitive:
(f/P)·dP/df = **−46** (central difference on the exact model), so any effective error ε of the
tank's resonance moves P by 46·ε. The trapezoidal rule at step h shifts an LC oscillation by
(ωh)²/12 relative; at `dt_max` = 7 ns ≈ T_r/1019 this is 3.2e-6 → 1.5e-4 in P, the 1 µΩ
device resistances change P by < 1e-7, and `ss_tol` = 1e-9 leaves a negligible residual. The
tolerance 1e-3 is six times that budget and still 600 times smaller than the FHA difference. A
mode-3 run with steps coarser than about T_r/400 cannot meet it.
