# Charge amplifier with an ideal operational amplifier (transient, capacitor loops)

Status **`active`**. Tool `transient_simulate`, element kind `op_amp` without `a_ol`/`gbw`.
The circuit of a capacitive voltage sensor: the coupling capacitance to the conductor feeds
the virtual ground of a charge amplifier. Source, C_s and the virtual short form a capacitor
loop (issue #303): the voltage of C_s is the source voltage, whatever its start value.

## Input

Sine source V = 325 V·sin(2π·50 Hz·t) from `line` to ground, coupling capacitance
C_s = 0.5 pF from `line` to the inverting input `n`, feedback C_f = 100 pF parallel to
R_f = 100 MΩ from `n` to `out`, ideal amplifier U1 with the output `out`, the non-inverting
input at ground and the inverting input at `n`. Capacitors start empty
(`initial_state: element_ic`). dt_max = 78.125 µs, `rel_tol` 1e-8, t_stop = 0.1 s. Samples at
0.5, 2, 4, 12.5, 50, 97.5 and 100 ms. The values are generic example values, not those of a
part.

## Derivation

The ideal amplifier holds v_n = 0 and takes no input current. Kirchhoff's current law at `n`:
C_s·dV/dt + C_f·dv_out/dt + v_out/R_f = 0, so

  τ·dv_out/dt + v_out = −(C_s/C_f)·τ·dV/dt  with τ = R_f·C_f = 10 ms.

Phasor solution (v = Im(X·e^(jωt))): X = −V̂·(C_s/C_f)·jωτ/(1 + jωτ). With ωτ = π:
|X| = 325·0.005·π/√(1 + π²) = **1.548 V** (the mid-band gain −C_s/C_f = −0.005 reduced by
the corner at 1/(2π·τ) = 15.9 Hz). From v_out(0) = 0:

  v_out(t) = Im(X·e^(jωt)) − Im(X)·e^(−t/τ).

Currents (n_plus → n_minus through the element): the source delivers C_s·dV/dt into C_s, so
i(V) = −C_s·V̂·ω·cos(ωt) (peak 51.05 nA); that current leaves `n` through the feedback
network and enters the amplifier output, i(U1) = +C_s·V̂·ω·cos(ωt).

| t | v_out in V | i(U1) in nA |
|---|------------|-------------|
| 0.5 ms | −0.247943 | 50.4224 |
| 2 ms | −0.862715 | 41.3010 |

## Tolerances

rel 2e-7 on v_out and the currents (SDIRK4 run, global error within 2.3·`rel_tol` of the
largest value of a state; the smallest sample is 0.16 of the amplitude, which gives 1.4e-7
of that sample), abs 1e-9 V on v_n.

Achieved (release): 1.2e-8 (v_out), 8.0e-9 (currents), v_n = 0 exactly.

## Oracle

`oracle.py` evaluates the closed form and checks it without the virtual ground: with a
finite gain A (v_out = −A·v_n) and u = v_out − v_n, the node equation is
(C_f + C_s/(1 + A))·du/dt = −u/R_f − C_s·dV/dt. It is solved with the matrix exponential
(source as an oscillator state) for A = 1e6 and 1e10; v_out converges to the closed form
(1e-5 and 1e-9 of V̂·C_s/C_f) and v_n to zero with 1/A.
