# Phase-shifted full bridge with recovery, simulated

Status **`active`** (tool `periodic_steady_state`, template `full_bridge`), the operating point of
[`../full-bridge-psfb-recovery`](../full-bridge-psfb-recovery/) in the simulation.
Oracle: [`tests/oracle/v40_commutation_losses.py`](../../../oracle/v40_commutation_losses.py).

In the simulated circuit the leakage takes the current of the outgoing diodes to zero before they block, so an ideal
diode shows no commutated current. The recovery therefore has to come from the output-inductor current at the start of
each commutation. Before jouleon-core 4.0.0 the simulation reported 0 W here and the closed form 0.909 W.

Expected value: **0.908760 W** for each of the rectifier diodes (devices 4 to 7), derived in the case above.

## Tolerance

`rel_tol` 2e-2: the forward voltages, the on-resistances and the output ripple of the simulated circuit move the
current at the commutation by about 1 % (the voltage drop of 0.7 V changes the slope of the freewheeling current
in the ratio 0.7 V/48 V).
