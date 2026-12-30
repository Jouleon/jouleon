# Boost with a SiC Schottky diode in the simulated steady state

Status **`active`** (tool `periodic_steady_state`, template `boost`), interface in
[`../../transient/README.md`](../../transient/README.md). Issue jouleon/jouleon#466.
Oracle: [`tests/oracle/v50_freewheel_turn_on.py`](../../../oracle/v50_freewheel_turn_on.py).

Operating point, model and derivation of [`boost-schottky-turn-on`](../boost-schottky-turn-on/README.md): the switch turns
on at 16 A with 88 µJ and off at 24 A with 60 µJ, 50 kHz, **7.4 W**. The simulation finds the diode that carried the current
before the turn-on in the circuit. Device 0 is the diode (0 W), device 1 the switch.

## Tolerance

`rel_tol` 0.02: the on-state voltages and the ripple of the output voltage shift the currents and the voltage at the
edges, which the ideal derivation leaves out (0.9 V + 0.02 Ω·20 A = 1.3 V of 800 V, 0.04 Ω·20 A = 0.8 V of 400 V).
