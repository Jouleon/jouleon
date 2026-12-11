# Integrator with an ideal operational amplifier (transient)

Status **`active`**. Tool `transient_simulate`, element kind `op_amp` without `a_ol`/`gbw`
(ideal amplifier, issue #308, package A3).

## Input

1 V DC source V1 from `in` to ground, R1 = 10 kΩ from `in` to the inverting input `n`,
C1 = 100 nF from `n` to `out` (feedback), v_c(0) = 0, ideal amplifier U1 with the output `out`,
the non-inverting input at ground and the inverting input at `n`. `initial_state: element_ic`,
dt_max = 20 µs, t_stop = 2 ms. Samples at 0.25, 1 and 2 ms.

## Derivation

The ideal amplifier holds v_n = v_p = 0 (virtual ground) and takes no input current. The
input current V/R1 therefore flows through C1: C1·d(v_n − v_out)/dt = V/R1, so

  v_out(t) = −V·t/(R1·C1) = −1 V/ms · t  (R1·C1 = 1 ms).

| t | v_out in V |
|---|------------|
| 0.25 ms | −0.25 |
| 1 ms | −1 |
| 2 ms | −2 |

Currents (n_plus → n_minus through the element): the source delivers V/R1, so i(V1) =
−0.1 mA; the amplifier output takes that current from C1, i(U1) = +0.1 mA (`out` → ground
through the amplifier).

## Tolerances

rel 1e-9 on v_out and the currents, abs 1e-9 V on v_n. The capacitor current is constant, so
the trapezoidal rule and the backward-Euler start are exact for the ramp; what is left is
rounding and the interpolation between steps (cubic, exact for a line).

Achieved (release): 8e-15.

## Oracle

`oracle.py` does not use the virtual ground: it gives the amplifier a finite gain A
(v_out = −A·v_n), which leaves the state equation R1·C1·(1 + A)·du/dt = V·(1 + A) − u of the
capacitor voltage u, and integrates it with `solve_ivp` for A = 1e12 and 1e14. v_out, v_n and
the currents of the A = 1e14 solution are the values it compares with `case.json` (the
finite-gain error of v_out is 1/A + t/(2·R1·C1·A) relative, 2e-14 at 2 ms); the ramp is its
self-check.
