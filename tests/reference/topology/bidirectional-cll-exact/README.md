# Bidirectional CLL, exact steady state with the on-resistance

Status **`active`** (tool `bidirectional_cll_losses` with `"method": "exact"`, the default), interface in
[`../README.md`](../README.md). Oracle:
[`tests/oracle/v32_resonant_resistive.py`](../../../oracle/v32_resonant_resistive.py).

## Operating point

Tank of Hillers/Christen/Biela 2012 (n = 12.5, L_s = L_p = 172 µH, C_s = 7.5 nF), 450 V → 48 V at 127 kHz,
the point of `bidirectional-cll-time-domain-po`. The first-harmonic approximation has no solution here.
R_DS(on) at 25 °C: 100 mΩ primary, 2 mΩ secondary (at 100 °C, per bridge and referred
to the primary: 0.26 Ω and 0.8125 Ω).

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
| P_out, I_in | **1133.5054 W**, **2.543952 A** |
| tank / transformer secondary RMS | **5.080610 A** / **29.618254 A** |
| magnetizing RMS | **3.923259 A** |
| primary i_on | **−6.144840 A** (ZVS) |
| all switches | **13.145874 W** |

The resistance lowers the power from 1683.03 W (ideal circuit) by a third: the power follows from the small
difference between the input voltage and the reflected output voltage, so a small voltage drop counts.

## Tolerance

`rel_tol` 1e-7: the shooting of the kernel closes the period to about 2e-9. Values that are 0 have `abs_tol` 1e-12.
