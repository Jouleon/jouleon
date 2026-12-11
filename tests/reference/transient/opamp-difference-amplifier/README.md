# Difference amplifier and its common-mode gain (ideal operational amplifier)

Status **`active`**. Tool `transient_simulate` with `initial_state: dc_operating_point`,
element kind `op_amp` (ideal, issue #308, package A3). The circuit behind an instrumentation
or current-sense amplifier: a small difference on a large common-mode voltage.

## Input

V1 = 100 V at `v1`, V2 = 100.25 V at `v2` (0.25 V difference on 100 V common mode). Two
stages share the inputs, each with R1 from `v1` to the inverting input, R2 as feedback, R3
from `v2` to the non-inverting input and R4 from there to ground; R1 = R3 = 1 kΩ, R2 = 10 kΩ.

- stage a: R4 = 10 kΩ (matched, R2/R1 = R4/R3);
- stage b: R4 = 10.1 kΩ (1 % off).

## Derivation

No input current, v_n = v_p: v_p = v2·R4/(R3 + R4), and KCL at the inverting input,
(v1 − v_p)/R1 = (v_p − v_out)/R2, gives

  v_out = v2·R4/(R3 + R4)·(1 + R2/R1) − v1·R2/R1.

- Matched: R4/(R3 + R4)·(1 + R2/R1) = R2/R1, so v_out = (R2/R1)·(v2 − v1) = 10 · 0.25 V
  = 2.5 V; the common mode does not appear.
- R4 = 10.1 kΩ: the two gains differ, the common-mode gain is
  A_cm = (R1·R4 − R2·R3)/(R1·(R3 + R4)) = 0.1/11.1 = 9.009e-3, and
  v_out = 100.25 · 10.1/11.1 · 11 − 100 · 10 = 3.4032 V: 0.90 V of error from 1 % mismatch
  at 100 V common mode (CMRR = 20·log10(10.0045/9.009e-3) = 60.9 dB).

## Tolerances

rel 1e-9: a linear DC solve. Stage b is the difference of two numbers near 1000 V, which
costs three digits of the 16.

Achieved (release): 5e-14.

## Oracle

`oracle.py` solves the nodal equations of the two inputs and the output with a finite
amplifier gain (1e6 and 1e7), extrapolates to infinite gain and asserts the closed form.
