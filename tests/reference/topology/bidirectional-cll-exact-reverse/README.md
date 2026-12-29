# Bidirectional CLL in reverse, exact steady state with the on-resistance

Status **`active`** (tool `bidirectional_cll_losses` with `"method": "exact"`, the default), interface in
[`../README.md`](../README.md). Oracle:
[`tests/oracle/v32_resonant_resistive.py`](../../../oracle/v32_resonant_resistive.py).

## Operating point

The converter of `bidirectional-cll-exact`, driven by the 40 V side into 450 V at 150 kHz. The magnetizing
inductance sits directly at the driving bridge, so the referred output voltage must not be below 450 V: n·40 V = 500 V.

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
| P_out, I_in | **−3103.8729 W** (power from secondary to primary), **−6.724027 A** |
| tank / transformer secondary RMS | **7.375084 A** / **110.869775 A** |
| magnetizing RMS | **2.763581 A** |
| secondary i_on | **−122.609175 A** (ZVS of the driving bridge) |
| all switches | **79.286934 W** |

## Tolerance

`rel_tol` 1e-7: the shooting of the kernel closes the period to about 2e-9. Values that are 0 have `abs_tol` 1e-12.
