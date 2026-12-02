# Phase-shifted full bridge without leakage inductance

Status **`active`** (V23-AI-01; was pending) until V23-CORE-04 (#236) and V23-AI-01: proposed tool `full_bridge_losses`,
interface in [`../README.md`](../README.md). Oracle:
[`tests/oracle/v23_full_bridge.py`](../../../oracle/v23_full_bridge.py).

## Expected tool call

`full_bridge_losses` with `v_in` = 400 V, `v_out` = 48 V, `i_out` = 20 A, `n` = 4 (N_p/N_s),
`l_lk` = 0, `i_ripple` = 4 A (output inductor, peak-to-peak), `f_sw` = 100 kHz,
`primary_device` R_DS(on) = 50 mΩ, `rectifier_diode` V_F0 = 0.5 V, r_F = 10 mΩ (full-bridge
diode rectifier), `t_j` = 25 °C. Positions: leading leg a (`a_upper`, `a_lower`), lagging leg b
(`b_upper`, `b_lower`); `duty` is the fraction of each half period with v_ab = ±V_in.

## Model and source

Isolated full-bridge buck-derived converter (Mohan, Undeland, Robbins, *Power Electronics*,
3rd ed., ch. 10), phase-shift modulation (Sabate, Vlatkovic, Ridley, Lee, Cho, APEC 1990):
both legs at 50 % duty without dead time, leg b shifted so that v_ab = ±V_in for D·T/2 and
0 (freewheeling through both upper or both lower switches) for the rest of each half period.
Ideal transformer (L_m = ∞), V_out constant. Volt-second balance of the output inductor:
D·(V_in/n − V_out) = (1 − D)·V_out, so D = n·V_out/V_in. During freewheeling the primary
current keeps circulating at i_o/n (limit L_lk → 0⁺: any leakage keeps the conducting
rectifier pair and the circulating current; with exactly L_lk = 0 the split would be
undetermined).

## Derivation

1. D = 4·48/400 = **0.48** (= duty_eff, duty loss **0**). Output inductor
   L_o = (V_in/n − V_out)·D·(T/2)/ΔI = 52·2.4 µs/4 = 31.2 µH (not an input; ripple at 2·f_sw).
2. Output current triangle 18 A ↔ 22 A (valley **18 A**, peak **22 A**); primary current
   magnitude i_o/n: 4.5 A ↔ 5.5 A in every interval, so
   I_p,rms² = (20/4)² + (4/4)²/12 = 25.083333 A², **I_p,rms = 5.008326 A**.
3. Input current: the source delivers i_p only while v_ab = ±V_in: I_in = D·(I_out/n) = **2.4 A**
   (= P/V_in = 960/400).
4. Every switch conducts half the period: I_rms = I_p,rms/√2 = **3.541422 A**, conduction
   25.0833/2·0.05 = **0.627083 W**.
5. Switching-instant currents (drain → source): the leading leg switches at the end of the
   active interval, at the peak i_pk/n = 5.5 A: the outgoing switch turns off at **+5.5 A**,
   the incoming one turns on at **−5.5 A** (ZVS, the reflected output current charges the leg).
   The lagging leg switches at the end of freewheeling, at the valley 18/4 = 4.5 A: off at
   **+4.5 A**, on at **−4.5 A** (with L_lk = 0 the ZVS energy ½·L_lk·i² is **0**: the lagging
   leg relies on the circulating current alone).
6. Signed averages over one period: lagging-leg switch (carries the primary current while v_ab
   is active and while freewheeling in its own direction) **+2.5 A**; leading-leg switch
   **−0.1 A** (it carries the circulating current backwards during freewheeling:
   ½·[0.48·5 − 0.52·5] A).
7. Rectifier diodes: each pair conducts the full output current for one half period:
   I_avg = **10 A** = I_out/2, I_rms² = ½·(400 + 16/12) = 200.667 A², **I_rms = 14.165686 A**,
   conduction 0.5·10 + 0.01·200.667 = **7.006667 W**.

## Oracle route

A brute-force simulation of the ideal circuit that only knows the bridge pattern, KVL and the
diode conduction rules (all four diodes while |n·i_p| < i_o, one pair otherwise), steady state
by bisection on the starting current; it must reproduce I_out, ΔI and I_p,rms to 1e-9.

## Tolerance

`rel_tol` 1e-9, `abs_tol` 1e-12 for the zero values (closed form).
