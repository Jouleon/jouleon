# Controller-design reference cases

Tool `controller_design` (`jouleon_core::circuit::control_design`): margins and load-step answer
of a digital voltage controller with given gains, so that the expected values do not depend on how
the design searches for its gains.

| Case | Checks |
|------|--------|
| `buck-pid` | PID at 48 V to 12 V, 20 A, 200 kHz: crossover 7.35 kHz, phase margin 68.9°, gain margin 5.71 |
| `buck-pi-light-load` | PI at 10 A: crossover only 306 Hz, gain margin 2.82 set by the resonance of the output filter |
| `boost-pid` | PID at 24 V to 48 V, 5 A, 100 kHz with the right half-plane zero of the boost |
| `buck-frequency-response` | Tool `circuit_frequency_response` (3.17): duty cycle to output voltage of a switched buck from 100 Hz to 80 kHz against V_in times the filter; derivation in its own README |

## Derivation

[`tests/oracle/v38_control_design.py`](../../oracle/v38_control_design.py) computes them without
the formulas of the kernel (Maksimović and Zane, *IEEE Trans. Power Electron.* 22(6), 2007):

1. The state (i_L, v_C) after one PWM period follows from the matrix exponentials of the on- and
   off-interval; the periodic state is its fixed point.
2. Central differences of this map with respect to the state and the duty cycle give the linear
   model at the sampling instants.
3. With the controller and the delay as further states the closed loop is one matrix. The gain
   margin is the factor on the gains at which its largest eigenvalue reaches the unit circle.
4. Crossover, phase margin and the maximum sensitivity come from a dense frequency sweep, the
   load-step answer from iterating the closed-loop map.

## Tolerance

10⁻⁶ relative for the figures (the finite differences are good to about 10⁻⁸), 10⁻⁸ for the duty
cycle.
