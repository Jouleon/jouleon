# B6 inverter, sine PWM, IGBT + diode losses

Status **`pending`**: tool `b6_losses` does not exist yet (P1-CORE-03, P1-CORE-04, P1-AI-02). The
input and result field names are a **proposal**; the tool author may rename fields (then update
`input` and the JSON pointers in `case.json` in the same PR) but must not change the physical
values or the expected numbers.

## Proposed tool interface

Input: `v_dc` (V), `i_peak` (A), `m` (modulation index, sine PWM without third harmonic,
0 ≤ m ≤ 1), `cos_phi`, `f_sw` (Hz), `t_j` (°C, junction temperature at which the device data
apply; this case has no temperature coefficients, so it does not influence the result) and
`device`, an inline generic example IGBT/diode pair (`example-igbt-1200v`, illustrative values,
no real datasheet; IGBT library records follow in P1-LIB-02):

| Field | Value | Unit |
|-------|-------|------|
| `u_ce0`, `r_ce` | 0.8, 0.008 | V, Ω (IGBT on-state U_CE = U_CE0 + r_CE·I) |
| `u_f0`, `r_f` | 0.9, 0.006 | V, Ω (diode U_F = U_F0 + r_F·I) |
| `e_on_ref`, `e_off_ref`, `e_rec_ref` | 6e-3, 8e-3, 4e-3 | J at `i_ref`, `v_ref` |
| `i_ref`, `v_ref` | 150, 600 | A, V |

Result, per device (one IGBT, one diode; all six of each are equal by symmetry):
`/igbt/{conduction_w, switching_w}`, `/diode/{conduction_w, reverse_recovery_w}`, `/total_w` = 6·(sum).
The diode recovery loss is checked under `reverse_recovery_w` (the name of `evaluate_project`);
the tool still repeats it as `switching_w`, a deprecated alias that is removed after one release
(P4-AI-01, #132), so the case does not use it.

## Input

V_dc = 600 V, Î = 100 A, m = 0.9, cos φ = 0.85, f_sw = 10 kHz.

## Model assumptions

f_sw ≫ f_out, ripple and dead time neglected, linear on-state characteristics, switching energies
linear in current and voltage (E_rec likewise, a common first-order approximation), no
temperature dependence in this case.

## Derivation

One leg: upper-IGBT duty d(θ) = (1 + m·sin θ)/2, phase current i(θ) = Î·sin(θ − φ). For i > 0 the
upper IGBT conducts during d and the lower diode during 1 − d (lower IGBT and upper diode are the
mirror image for i < 0). Averaging over the output period:

P_T,cond = (1/2π)∫_(i>0) d·(U_CE0·i + r_CE·i²) dθ = U_CE0·Î·(1/(2π) + m·cos φ/8) + r_CE·Î²·(1/8 + m·cos φ/(3π))

P_D,cond = (1/2π)∫_(i>0) (1 − d)·(U_F0·i + r_F·i²) dθ = U_F0·Î·(1/(2π) − m·cos φ/8) + r_F·Î²·(1/8 − m·cos φ/(3π))

These are the standard application-note formulas of the catalogue row. Switching: each device
switches during the half period in which its current flows, mean switched current Î/π:

P_T,sw = f_sw·(E_on + E_off)·(Î/(π·I_ref))·(V_dc/V_ref), P_D,sw = f_sw·E_rec·(Î/(π·I_ref))·(V_dc/V_ref).

Numbers (m·cos φ = 0.765):

| Quantity | Evaluation | Value |
|----------|-----------|-------|
| P_T,cond | 0.8·100·(0.1591549 + 0.095625) + 0.008·1e4·(0.125 + 0.0811690) | 36.875917 W |
| P_D,cond | 0.9·100·(0.1591549 − 0.095625) + 0.006·1e4·(0.125 − 0.0811690) | 8.347554 W |
| P_T,sw | 1e4·14e-3·(100/(150π))·1 | 29.708923 W |
| P_D,sw | 1e4·4e-3·(100/(150π))·1 | 8.488264 W |
| Total | 6·(36.875917 + 29.708923 + 8.347554 + 8.488264) | 500.523943 W |

`oracle.py` integrates the local averages numerically (`scipy.integrate.quad`) instead of using
the closed forms, and asserts that both agree to 1e-11.

## Tolerances

rel 1e-9 for all values: closed-form arithmetic (backlog P1-CORE-04 asks for rel 1e-9). A tool
that integrates over θ numerically must reach the same accuracy or justify a different tolerance.
