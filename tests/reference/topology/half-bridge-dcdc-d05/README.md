# DC-DC half bridge at the symmetric duty D = 0.5 (buck mode)

Status **`pending`**: tool `half_bridge_losses` does not exist yet (P1-CORE-02, P1-AI-02). Input and
result field names are a **proposal** modelled on `buck_losses`. The tool author may rename fields
(then update `input` and the JSON pointers in `case.json` in the same PR), but must not change the
physical values or the expected numbers.

## Circuit and proposed tool interface

Synchronous DC-DC half bridge: MOSFET phase leg (high side from V_dc to the switch node, low side
from the switch node to 0), inductor from the switch node to an output held at V_out (voltage
source, battery or DC link). The average inductor current is signed, so one model covers buck mode
(I > 0, power to the output) and boost mode (I < 0, power from the output to V_dc).

Input: `v_dc` (V), `v_out` (V, 0 < v_out < v_dc), `i_l_avg` (A, signed average inductor current,
positive towards the output), `i_ripple` (A, peak-to-peak, ≥ 0), `f_sw` (Hz), `high_side` /
`low_side` (library ids), `t_ambient` (°C), `r_th_case_ambient` (K/W per switch).
Result: `duty`, `high_side` and `low_side` with `{ i_rms_a: A, conduction_w: W, switching_w: W,
t_j_c: °C }`, `total_w` (W).

## Model

- Duty D = V_out/V_dc (lossless volt-second balance). With a channel that conducts both ways the
  leg stays in CCM for any sign of the current. The current rises by ΔI during D·T in both modes
  (V_L = V_dc − V_out > 0), so the high side turns on at the valley I_v = I − ΔI/2 and off at the
  peak I_p = I + ΔI/2.
- Switch RMS: I_HS² = D·(I² + ΔI²/12), I_LS² = (1 − D)·(I² + ΔI²/12), independent of the sign of I.
- Switching (energies linear in |i| and V_dc, symmetric under swapping the switches and i → −i):

  | Event | Current | I > 0 at the event | I < 0 at the event |
  |-------|---------|--------------------|--------------------|
  | end of on-time: HS off, LS on | I_p | HS hard turn-off E_off(I_p); LS turn-on at zero voltage (its body diode already conducts) | HS turns off into its own body diode (0); LS hard turn-on E_on(\|I_p\|) |
  | end of off-time: LS off, HS on | I_v | LS turns off into its own body diode (0); HS hard turn-on E_on(I_v) | LS hard turn-off E_off(\|I_v\|); HS turn-on at zero voltage (0) |

  The current that flows at the event decides which switch commutates against V_dc. This is the
  reasoning of `topology/buck-forced-ccm-zvs`, applied to both switches.
- R_DS(on)(T) = R_25·(1 + α(T − 25 °C)), one thermal path per switch, linear fixed point for T_j.

## Input

V_dc = 800 V, V_out = 400 V, I = +20 A, ΔI = 8 A (I_v = 16 A, I_p = 24 A), f_sw = 50 kHz,
T_a = 40 °C, two `example-sic-1200v` (generic example part: R_25 = 25 mΩ, α = 0.004 1/K,
E_on = 500 µJ, E_off = 150 µJ at 40 A / 800 V, R_th,jc = 0.35 K/W), R_th,ca = 1 K/W, so
R_th,ja = 1.35 K/W.

## Derivation

1. D = 0.5.
2. I_L,rms² = 400 + 64/12 = 405.333 A². At D = 0.5 both switches carry I_rms² = 202.667 A²,
   so **I_rms,HS = I_rms,LS = 14.236104 A**. The conduction losses are equal at equal temperature:
   P_c0 = 202.667·0.025 = 5.066667 W for both.
3. Both events happen at positive current. HS: E_on(16 A) + E_off(24 A) =
   (500·16 + 150·24)/40 µJ = 290 µJ, so P_sw,HS = 50 kHz·290 µJ = 14.5 W. LS: 0 (both of its
   events are soft).
4. Loop gain k = 1.35·5.066667·0.004 = 0.02736 for both switches.
   - HS: T_j = (40 + 1.35·(14.5 + 5.066667·0.9))/(1 − k) = 65.731/0.97264 = 67.579988 °C,
     P_c = 5.066667·(1 + 0.004·42.579988) = 5.929621 W.
   - LS: T_j = (40 + 1.35·5.066667·0.9)/0.97264 = 46.156/0.97264 = 47.454351 °C,
     P_c = 5.521742 W.
   - Check of the symmetry: P_c,HS/P_c,LS = 1.170320/1.089817 = 1.073868. The ratio comes from
     the temperature coefficient alone, because the RMS currents are equal.
5. Total = 5.929621 + 14.5 + 5.521742 = 25.951363 W.

`oracle.py` (shared model `../half_bridge_oracle.py`) gets the RMS currents by integrating the
waveform numerically, reads valley and peak from the same waveform, applies the event table, and
finds T_j with a root finder.

## Tolerances

- `duty` and `i_rms_a`: rel 1e-12 (closed-form arithmetic).
- Switching: rel 1e-9 for the non-zero value, abs 1e-12 W for the zero value.
- Conduction, T_j, total: rel 1e-6. This assumes the same fixed-point stop as `buck_losses`
  (1e-6 K); k = 0.027 gives an error ≤ 3e-8 K.
