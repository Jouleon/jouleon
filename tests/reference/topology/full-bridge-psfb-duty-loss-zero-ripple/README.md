# Phase-shifted full bridge with leakage inductance and zero output ripple

Status **`active`** (tool `full_bridge_losses`, V23-AI-01; model V23-CORE-04, #236). Written in
the physics review V23-VER-02 part 2 (#239) as the active counterpart of the pending
`full-bridge-psfb-duty-loss`: with a current-source output (`i_ripple` = 0, L_o → ∞) the
textbook duty-cycle loss is exact, so the commutation model can be checked to 1e-9 while the
finite-ripple case waits for the exact interval solution. Oracle: [`oracle.py`](oracle.py).

## Expected tool call

As `full-bridge-psfb-duty-loss` (400 V → 48 V, 20 A, n = 4, `l_lk` = 5 µH referred to the
primary, 100 kHz, `primary_device` R_DS(on) = 50 mΩ, `rectifier_diode` V_F0 = 0.5 V,
r_F = 10 mΩ, `t_j` = 25 °C) with `i_ripple` = 0. Positions as in `full-bridge-psfb-no-leakage`
(leading leg a, lagging leg b).

## Model and source

Ideal circuit of `full-bridge-psfb-no-leakage` plus L_lk in series with the primary (Sabate,
Vlatkovic, Ridley, Lee, Cho, APEC 1990; duty loss as in Mohan, Undeland, Robbins, *Power
Electronics*, 3rd ed., ch. 10). With i_o = I_out constant, each half period from the
lagging-leg transition at t = 0:

1. commutation [0, t_c]: v_ab = +V_in, all four rectifier diodes conduct (output 0), so L_lk
   sees V_in and i_p rises linearly from −I_out/n to +I_out/n:
   t_c = 2·L_lk·I_out/(n·V_in);
2. active [t_c, t_a]: one diode pair, i_p = I_out/n, rectifier output V_in/n;
3. freewheeling [t_a, T/2]: v_ab = 0, i_p = I_out/n circulates.

Volt-second balance of the output inductor: (V_in/n)·(t_a − t_c) = V_out·T/2, so
duty_eff = (t_a − t_c)/(T/2) = n·V_out/V_in and D = duty_eff + ΔD with
ΔD = t_c/(T/2) = 4·f·L_lk·I_out/(n·V_in). In the finite-ripple case the commutation starts
from i_o(0) < I_out and i_o keeps falling during t_c, which is why the first-order formula is
10 % off there; here both effects vanish.

## Derivation

T/2 = 5 µs, I_out/n = 5 A.

1. t_c = 2·5e-6·20/(4·400) = **125 ns**, ΔD = 0.125/5 = **0.025**, duty_eff = 4·48/400 =
   **0.48**, D = **0.505** (t_a = 2.525 µs).
2. Output current constant: valley = peak = **20 A**.
3. Input current: the source delivers i_p while v_ab = +V_in; the ramp over t_c averages 0:
   I_in = 5 A·(t_a − t_c)/(T/2) = 5·0.48 = **2.4 A** = P/V_in (power balance of the lossless
   model).
4. Primary RMS: the ramp contributes (I/n)²/3 over t_c, the rest (I/n)²:
   I_p,rms² = 25·(1 − 2·0.125/(3·5)) = 24.583333 A², **I_p,rms = 4.958158 A**.
5. Every switch conducts half the period: I_rms = I_p,rms/√2 = **3.505947 A**, conduction
   24.5833/2·0.05 = **0.614583 W**.
6. Switching-instant currents (drain → source): the lagging leg switches at the start of the
   commutation, at i_p = ∓5 A: on at **−5 A**, off at **+5 A**; ZVS energy
   ½·L_lk·(I_out/n)² = ½·5e-6·25 = **62.5 µJ**. The leading leg switches at the end of the
   active interval, also at ∓5 A (zero ripple).
7. Signed averages over one period: lagging switch (ramp averages 0, then +5 A for
   T/2 − t_c) 5·(1 − 0.025)/2 = **2.4375 A**; leading switch (−5 A freewheeling for
   T/2 − t_a, ramp, +5 A for t_a − t_c) 5·(0.48 − 0.495)/2 = **−0.0375 A**.
8. Rectifier diodes: each pair ramps 0 → 20 A over t_c, carries 20 A to T/2, ramps 20 A → 0
   over t_c in the next half and is off for the rest: I_avg = **10 A**,
   I_rms² = (20²/2)·(1 − t_c/(3·T/2)) = 198.333333 A², **I_rms = 14.083087 A**, conduction
   0.5·10 + 0.01·198.3333 = **6.983333 W**.

## Oracle route

[`oracle.py`](oracle.py): route 1 is the closed form above; route 2 is a time-stepping
simulation of the ideal circuit that only knows the bridge pattern, KVL and the rectifier rule
(all four diodes while |n·i_p| < I_out, one pair after), with the commutation end located
exactly and the duty found by bisection on the mean rectifier output voltage. Self-checks:
duty and t_c agree to 1e-12, primary mean square to 1e-9, power balance to 1e-12.
No Jouleon code is run.

## Tolerance

`rel_tol` 1e-9 for every value: closed form, no root finder and no series. The case fails a
model that takes the duty loss from the ripple valley instead of the commutated current, omits
the commutation ramp from the RMS values or the rectifier overlap, or loses the power balance
(I_in ≠ P/V_in).
