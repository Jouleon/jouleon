# Non-inverting amplifier with a single-pole operational amplifier: gain and bandwidth

Status **`active`**. Tool `transient_simulate`, element kind `op_amp` with `a_ol`, `gbw` and
`r_out` (issue #308, package A3).

## Input

V1 = 0.1 V DC at the non-inverting input (`initial_state: element_ic`, so it acts as a step
at t = 0), R1 = 1 kΩ from the inverting input `n` to ground, R2 = 10 kΩ from `n` to `out`.
Amplifier U1: A_OL = 1e5, GBW = 1 MHz, r_out = 50 Ω. dt_max = 20 ns, rel_tol 1e-6,
t_stop = 20 µs. Samples at 1, 2, 5 and 20 µs.

## Model

The tool builds the amplifier from elements (`jouleon_core::circuit::Circuit::op_amp_single_pole`):
a VCCS g_m·(v_p − v_n) into an internal node with R = A_OL/g_m and C = g_m/(2π·GBW) to ground,
then a VCVS with gain 1 and the output resistance. The internal voltage e follows

  e(s) = A(s)·(v_p − v_n),  A(s) = A_OL/(1 + s·A_OL/ω_u),  ω_u = 2π·GBW,

a single pole at f_p = GBW/A_OL = 10 Hz and unity gain at GBW.

## Derivation

The feedback network loads the output through r_out: v_out = k·e with
k = (R1 + R2)/(R1 + R2 + r_out) = 0.995475, and v_n = β·v_out with β = R1/(R1 + R2) = 1/11.
Inserted: (A_OL/ω_u)·de/dt = A_OL·(v_in − β·k·e) − e, one first-order equation with

- final value: v_out = G·V, G = k·A_OL/(1 + β·k·A_OL) = 10.998785 (ideal 11; the error
  1/(β·k·A_OL) = 1.1e-4 is the finite loop gain),
- time constant: τ = 1/(ω_u·(β·k + 1/A_OL)) = 1.75847 µs, i.e. the closed-loop bandwidth
  f_c = GBW·(β·k + 1/A_OL) = 90.51 kHz (gain-bandwidth trade: 11 · 90.5 kHz ≈ 1 MHz).

v_out(t) = G·V·(1 − e^(−t/τ)); the output delivers the divider current, so the branch
current of the buffer `U1.buf` is −v_out/(R1 + R2).

| t | v_out in V | i(U1.buf) in A |
|---|------------|----------------|
| 1 µs | 0.477046 | −4.33678e-5 |
| 2 µs | 0.747184 | −6.79258e-5 |
| 5 µs | 1.035834 | −9.41668e-5 |
| 20 µs | 1.099866 | −9.99878e-5 |

## Tolerances

Samples at 1, 2 and 5 µs: rel 1e-4 at dt_max = τ/88 and rel_tol 1e-6. Global error of the
trapezoidal rule on a first-order lag: (1/12)·(h/τ)² relative to the value at most (see
[`rc-step`](../rc-step/README.md)) = 1.1e-5; the oracle's own fixed-step run measures 1.07e-5.
The tolerance leaves a factor 9; a first-order method ((h/τ)/2 = 5.7e-3) fails on purpose.

Sample at 20 µs (11.4·τ, settled to 1.1e-5): rel 1e-7. The time-step error has decayed with
the transient ((t/τ)·e^(−t/τ)·(h/τ)²/12 = 1.4e-9, the oracle's own run measures 1.41e-9), so
this sample tests the final value G·V, i.e. the finite loop gain: an ideal amplifier (gain 11)
would be off by 1.105e-4 and fails.

Achieved (release, 1002 steps): 5.2e-6 at 1 to 5 µs, 1.4e-9 at 20 µs.

## Oracle

`oracle.py` does not insert the divider factors k and β: it solves the nodal equations of
the feedback network (r_out, R2, R1) numerically for the nodes `out` and `n`, integrates the
state equation of the internal amplifier voltage with `solve_ivp` (Radau, rtol 1e-12), and
takes the buffer current from the drop across r_out. The closed form above is its self-check;
it also measures the trapezoidal error at dt_max.
