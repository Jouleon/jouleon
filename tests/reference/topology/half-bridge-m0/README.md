# Half bridge, sine PWM at m = 0: symmetric device losses

Status **`pending`**: tool `half_bridge_losses` does not exist yet (P1-CORE-02, P1-AI-02).
The input and result field names below are a **proposal** modelled on `buck_losses`. The tool
author may rename fields (then update `input` and the JSON pointers in `case.json` in the same
PR), but must not change the physical values or the expected numbers.

## Proposed tool interface

Input: `v_dc` (V), `i_peak` (A, amplitude of the sinusoidal phase current), `m` (modulation index,
0…1, sine PWM, reference u = m·V_dc/2·sin θ), `cos_phi` (displacement factor between reference
voltage and phase current), `f_sw` (Hz), `high_side` / `low_side` (library ids), `t_ambient`
(°C), `r_th_case_ambient` (K/W per switch). Result: as `buck_losses`, i.e.
`/high_side/{conduction_w, switching_w, t_j_c}`, `/low_side/...`, `/total_w`.

## Input

V_dc = 800 V, Î = 40 A, m = 0, cos φ = 0.8, f_sw = 20 kHz, T_a = 40 °C, two `example-sic-1200v`
(generic example part: R_DS(on),25 = 25 mΩ, α = 0.004 1/K, E_on = 500 µJ, E_off = 150 µJ at
40 A / 800 V, R_th,jc = 0.35 K/W) with R_th,ca = 0.5 K/W (R_th,ja = 0.85 K/W).

## Model assumptions

f_sw ≫ f_out (local switching-period averages; the output frequency drops out), current ripple
neglected, dead time neglected, MOSFET channel conducts in both directions (synchronous; no body
diode conduction), switching energy linear in |i| and V_dc, the device that switches hard is the
one that takes over the current from the other device's channel/body diode: the high side while
i > 0, the low side while i < 0.

## Derivation

High-side duty d(θ) = (1 + m·sin θ)/2, phase current i(θ) = Î·sin(θ − φ).

1. **Conduction.** Mean square current of the high side
   I_HS² = (1/2π)∫ i²·d dθ = Î²/4 + (m·Î²/2)·(1/2π)∫ sin²(θ − φ)·sin θ dθ = Î²/4,
   because sin²(·)·sin(·) contains only the 1st and 3rd harmonic (zero mean). Same for the low side
   with 1 − d. So I_rms² = Î²/4 = 400 A² per switch — for any m and φ with a bidirectional
   channel; at m = 0 additionally d ≡ 1/2, so the symmetry is obvious.
   P_c0 = 400·0.025 = 10 W.
2. **Switching.** Mean switched current per output period (1/2π)∫_φ^(φ+π) Î·sin(θ − φ) dθ = Î/π:
   P_sw = f_sw·(E_on + E_off)·(Î/(π·I_ref))·(V_dc/V_ref) = 20e3·650e-6·(1/π)·1 = 13/π
   = 4.138029 W per switch.
3. **T_j** (linear fixed point, k = R·P_c0·α = 0.85·10·0.004 = 0.034):
   T_j = (40 + 0.85·(4.138029 + 10·0.9))/0.966 = 52.968245 °C, P_c = 10·(1 + 0.004·27.968245)
   = 11.118730 W.
4. Total = 2·(11.118730 + 4.138029) = 30.513517 W.

**Symmetry check:** every high-side value equals the low-side value.

`oracle.py` integrates i²·d, i²·(1 − d) and |i| numerically over one output period
(`scipy.integrate.quad`) and solves T_j with a root finder; the closed forms above are its
self-checks.

## Tolerances

Switching rel 1e-9 (closed-form arithmetic). Conduction, T_j, total rel 1e-6, assuming the tool
uses the same fixed-point stop (1e-6 K) as `buck_losses`; k = 0.034 gives an error ≤ 4e-8 K.
If the tool integrates over θ numerically instead of using the closed form, its quadrature error
must stay below 1e-9 relative for the switching value, or the tolerance must be justified anew.
