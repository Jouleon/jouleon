# CLLC, exact steady state with the on-resistance

Status **`active`** (tool `cllc_losses` with `"method": "exact"`, the default), interface in
[`../README.md`](../README.md). Oracle:
[`tests/oracle/v32_resonant_resistive.py`](../../../oracle/v32_resonant_resistive.py).

## Operating point

Tank of `cllc-fha` (n = 1, L_r1 = L_r2 = 30 µH, C_r1 = C_r2 = 37.5 nF, L_m = 150 µH, f_r = 150.05 kHz),
400 V → 380 V at 140 kHz, below the resonance. R_DS(on) = 50 mΩ at 25 °C, so 130 mΩ per bridge at 100 °C.

## Model and route

The switched circuit as it is, no first-harmonic approximation: the driving bridge applies ±V_d, the
rectifier bridge conducts with ±V_r or blocks, and every bridge has two switches in series,
R = 2·R_DS(on)·(1 + 0.004·75) at T_j = 100 °C. In half-wave symmetry x(T/2) = −x(0).

With the driven side d and the rectifier side r (both referred to the primary) the flux linkages
λ_d = (L_d + L_m)·i_d − L_m·i_r and λ_r = L_m·i_d − (L_m + L_r)·i_r obey
λ_d' = ±V_d − R_d·i_d − v_d and λ_r' = v_r + R_r·i_r ± V_r. A blocked rectifier has i_r = 0 and starts to
conduct when its open voltage reaches V_r. The oracle solves this piecewise linear system with the matrix
exponential, finds the rectifier events, and closes the half period with Newton shooting.

Checks inside the oracle: without resistance it gives the values of `v23_resonant_lib`; an RK4 run
of the half period returns −x(0); P_d = P_r + R_d·I_d² + R_r·I_r².

Losses per switch: I_rms²·R_DS(on)(T_j), with I_rms the tank RMS over √2; turn-off (and turn-on for a
positive current) with the energies scaled by I/I_ref and V/V_ref; the rectifier switches at zero current.

## Results

| Quantity | Value |
|---|---|
| P_out, I_in | **6970.1917 W**, **17.703547 A** |
| primary / secondary tank RMS | **20.577420 A** / **20.788491 A** |
| magnetizing RMS | **2.638226 A** |
| primary i_on | **+4.141175 A**: the primary switches turn on hard |
| conduction per switch, primary / secondary | **13.761481 W** / **14.045244 W** |
| all switches | **113.545958 W** |

Power balance: 400 V·17.703547 A = 7081.419 W = 6970.192 W + 0.13 Ω·(20.577420² + 20.788491²) A².

## Tolerance

`rel_tol` 1e-7: the shooting of the kernel closes the period to about 2e-9. Values that are 0 have `abs_tol` 1e-12.
