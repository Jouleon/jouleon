# Sine source on a capacitive divider (transient, capacitor loop)

Status **`active`**. Tool `transient_simulate`. The reproduction of issue #303: a loop of a
voltage source and capacitors only, which the adaptive transient rejected as a singular matrix.

## Input

Sine source V = 325 V·sin(2π·50 Hz·t) from `a` to ground, C1 = 1 µF from `a` to `b`,
C2 = 1 µF from `b` to ground, R = 1 kΩ across C2. Both capacitors start empty
(`initial_state: element_ic`); V(0) = 0, so the start values satisfy the loop law
v_C1 + v_C2 = V. dt_max = 78.125 µs (T/256), `rel_tol` 1e-8, t_stop = 0.1 s (five periods).
Samples at 0.5, 2, 4, 12.5, 50, 97.5 and 100 ms.

## Derivation

Kirchhoff's current law at `b`: C1·d(V − v_b)/dt = C2·dv_b/dt + v_b/R, so

  τ·dv_b/dt + v_b = k·τ·dV/dt  with τ = R·(C1 + C2) = 2 ms, k = C1/(C1 + C2) = 0.5.

Phasor solution for V = V̂·sin(ωt) (v = Im(X·e^(jωt))): X = V̂·k·jωτ/(1 + jωτ). With
ωτ = 0.6283: |X| = V̂·ωR·C1/√(1 + (ωτ)²) = 325·0.31416/1.18101 = **86.45 V** (the value named
in the issue). From v_b(0) = 0 the start transient −Im(X)·e^(−t/τ) is added:

  v_b(t) = Im(X·e^(jωt)) − Im(X)·e^(−t/τ),  Im(X) = V̂·k·ωτ/(1 + (ωτ)²) = 73.20 V.

The source current (n_plus → n_minus through the source) is minus the current of C1:
i(V) = −C1·d(V − v_b)/dt.

| t | v_b in V | i(V) in A |
|---|----------|-----------|
| 0.5 ms | 22.4862 | −0.061665 |
| 2 ms | 59.3273 | −0.070965 |
| 100 ms | 73.2026 | −0.087652 |

At 100 ms (five periods) the start transient has decayed (e^(−50)), and v_b = Im(X).

## Tolerances

rel 2e-7 on every sample. The run has smooth sources and no switches, so error-controlled
steps use SDIRK4, whose global error stays within 2.3·`rel_tol` of the largest value of a
state (`circuit::switching` module docs); the smallest sample is 0.22 of the amplitude, which
gives 1.0e-7 of that sample. The limit is 2e-7.

Achieved (release): 4.8e-9 (v_b), 4.7e-9 (i).

## Oracle

`oracle.py` evaluates the closed form and checks it two ways without it: the node equation
as a linear system with the source as an oscillator state, solved with the matrix
exponential (agreement 1e-11), and the full circuit with both capacitor voltages as states
and a resistance r_s in series with the source, which removes the loop (exact solution from
phasor and eigenmodes). With r_s = 10 mΩ and 0.1 mΩ the values converge linearly to the
closed form (2.8e-6 and 3.0e-8 of the amplitude).
