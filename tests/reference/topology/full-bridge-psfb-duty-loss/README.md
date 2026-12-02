# Phase-shifted full bridge with leakage inductance: duty loss

Status **`pending`**: the tool `full_bridge_losses` exists (V23-AI-01), but its mode-1 model
(V23-CORE-04, #236) is first order in ε = L_lk/(n²·L_o) (≈ 1 % here): it keeps the buck
triangle I_out ∓ ΔI/2 with the slopes of L_o alone, i.e. it neglects L_lk/n² in series with L_o
during the active and freewheeling intervals and the shift of ⟨i_o⟩ caused by the commutation
interval (its t_c = 2·L_lk·I_v/(n·V_in − L_lk·m_f) is exact for that triangle). The
physics review V23-VER-02 part 2 (#239) measured relative deviations from the exact values of
2.2e-4 (duty), 2.3e-4 (duty_eff), 2.1e-4 (I_in, which breaks the power balance of the lossless
model: 2.39951 A instead of 2.4 A), 1.4e-4 (ZVS energy) and 1.0e-2 (leading-leg signed
average), against `rel_tol` 1e-6. Activate once the model solves the interval equations below
exactly (follow-up task). The counterpart without ripple, where the first-order duty loss is
exact, is active: [`full-bridge-psfb-duty-loss-zero-ripple`](../full-bridge-psfb-duty-loss-zero-ripple/README.md).
Oracle: [`tests/oracle/v23_full_bridge.py`](../../../oracle/v23_full_bridge.py).

## Expected tool call

As `full-bridge-psfb-no-leakage` (template defaults) with `l_lk` = 5 µH (referred to the
primary). The output voltage, current and ripple are given, so the model must find the primary
duty that delivers them.

## Model and source

Same ideal circuit as the no-leakage case plus L_lk in series with the primary (Sabate et al.,
APEC 1990; duty loss as in Mohan/Undeland/Robbins ch. 10 and the PSFB application literature).
Per half period from the lagging-leg transition at t = 0:

1. commutation [0, t_c]: v_ab = +V_in, all four diodes conduct (rectifier output 0), i_p rises at
   V_in/L_lk from −i_o(0)/n to +i_o(t_c)/n, i_o falls at V_out/L_o;
2. active [t_c, t_a]: one diode pair, i_p = i_o/n, di_o/dt = (V_in/n − V_out)/(L_o + L_lk/n²);
3. freewheeling [t_a, T/2]: v_ab = 0, the same pair conducts, di_o/dt = −V_out/(L_o + L_lk/n²).

The duty loss is t_c/(T/2) with t_c = L_lk·(i_o(0) + i_o(t_c))/(n·V_in). Unknowns i_o(0), t_c,
t_a and L_o follow from: the commutation equation, periodicity, ⟨i_o⟩ = I_out and the
peak-to-peak ripple ΔI = i_o(t_a) − i_o(t_c) (solved by Newton to 1e-15).

## Results

| Quantity | Value |
|----------|-------|
| i_o(0) at the lagging transition | 18.175199 A (above the valley: i_o still falls during t_c) |
| valley i_o(t_c), peak i_o(t_a) | **17.999563 A**, **21.999563 A** |
| t_c, t_a, L_o | 113.046 ns, 2.513595 µs, 30.8946 µH |
| duty t_a/(T/2), duty_eff, duty_loss | **0.502719**, **0.480110**, **0.022609** |
| I_in = P/V_in | **2.4 A** (power balance, lossless model) |
| primary RMS | **4.977460 A** |
| lagging leg: i_on, i_off | **−4.543800 A**, **+4.543800 A** (= ∓i_o(0)/n) |
| ZVS energy ½·L_lk·(i_o(0)/n)² | **51.615 µJ** |
| leading leg: i_on, i_off | **−5.499891 A**, **+5.499891 A** (= ∓i_pk/n) |
| switch RMS, conduction (all four) | **3.519596 A**, **0.619378 W** |
| signed average: leading, lagging | **−0.048634 A**, **+2.448634 A** |
| rectifier diode: I_avg, I_rms, conduction | **10 A**, **14.122098 A**, **6.994336 W** |

Comparison with first-order formulas (not expected values): the usual duty loss
ΔD = 4·f·L_lk·I_out/(n·V_in) = 0.025 is **10.6 % high** because the commutation happens near
the ripple valley, not at I_out; with the nominal valley I_out − ΔI/2 = 18 A it is 0.0225
(−0.48 %).

## Oracle route

Interval equations by Newton; then a brute-force simulation of the circuit (bridge pattern,
KVL, diode rules, the commutation end located exactly) with that duty and L_o must reproduce
I_out, ΔI and I_p,rms to 1e-9; power balance V_in·I_in = V_out·I_out to 1e-9.

## Tolerance

`rel_tol` 1e-6: the expected values come from a root finder; a model may use its own root
finder (or fixed-point iteration) with a looser stop criterion than the oracle's 1e-15. 1e-6
still separates the exact solution from the first-order ΔD (10 %) and from the valley form
(0.5 %).
