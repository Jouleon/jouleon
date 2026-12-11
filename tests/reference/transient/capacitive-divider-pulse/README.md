# Pulse source on a capacitive divider (transient, charge redistribution)

Status **`active`**. Tool `transient_simulate`. A loop of a voltage source and capacitors only
(issue #303) whose source jumps: the capacitor voltages cannot stay, charge shifts through the
loop at every edge, also at the start.

## Input

Pulse source V from `a` to ground: 0 V and 10 V, high for 2 ms from t = 0, period 5 ms.
C1 = 1 µF from `a` to `b`, C2 = 3 µF from `b` to ground, R = 1 kΩ across C2. Both capacitors
start empty (`initial_state: element_ic`), which does not fit V(0) = 10 V. dt_max = 4 µs,
`rel_tol` 1e-8, t_stop = 12 ms. Samples at 0, 1, 2, 3.5, 5, 6 and 11 ms (0, 2 and 5 ms are
edges).

## Derivation

Node `b` touches the source only through C1. At an edge of height ΔV the resistor carries no
charge in zero time, so the same charge flows through C1 and C2:
C1·(ΔV − Δv_b) = C2·Δv_b, and

  Δv_b = ΔV·C1/(C1 + C2) = ±2.5 V.

Between the edges the source is constant and C1 + C2 discharge through R:
v_b ∝ e^(−t/τ), τ = R·(C1 + C2) = 4 ms. The source current (n_plus → n_minus through the
source) is minus the current of C1: i(V) = −C1·d(V − v_b)/dt = C1·dv_b/dt = −C1·v_b/τ.

| t | v_b in V | |
|---|----------|-|
| 0 (after the edge) | 2.5 | start values redistributed |
| 1 ms | 2.5·e^(−0.25) = 1.947002 | |
| 2 ms (after the edge) | 2.5·e^(−0.5) − 2.5 = −0.983673 | |
| 3.5 ms | −0.983673·e^(−0.375) = −0.676068 | |
| 5 ms (after the edge) | −0.983673·e^(−0.75) + 2.5 = 2.035346 | |

A sample on an edge is the value after it; the waveforms hold both values. The run starts
with the redistributed values and reports that in `warnings`.

## Tolerances

rel 1e-6 on every sample. The jumps are exact up to rounding. Between them the trapezoidal
rule (a pulse source keeps it on every step) multiplies the decay by a factor that is
(t/τ)·(h/τ)²/12 off: with h = dt_max = τ/1000 and t = 11 ms that is 2.3e-7.

Achieved (release): 6.4e-8.

## Oracle

`oracle.py` chains the jumps and decays and checks them without the jump rule: the full
circuit with both capacitor voltages as states and a resistance r_s in series with the
source, which removes the loop and turns every jump into a fast transient (exact piecewise
solution from the eigenmodes). With r_s = 10 mΩ and 0.1 mΩ it converges linearly to the
closed form (1.2e-6 and 1.2e-8 of the jump).
