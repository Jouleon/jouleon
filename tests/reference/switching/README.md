# Reference cases of real switching edges

Tool `double_pulse_test` (`jouleon_core::circuit::detailed`): one turn-on and one turn-off of a half
bridge with a MOSFET model from datasheet values.

| Case | Checks |
|------|--------|
| `hemt-double-pulse` | GaN-like HEMT without body diode, 400 V, 15 A: E_on, E_off, heat in the chip, dv/dt, peaks of current and voltage, gate voltage of the freewheeling device |

## Derivation

[`tests/ngspice/double_pulse.py`](https://github.com/jouleon/jouleon-core/blob/v3.5.0/tests/ngspice/double_pulse.py)
of jouleon-core writes the same half bridge as an ngspice netlist with behavioural sources (channel
current, charges of the capacitances) and evaluates the curves. It does not use jouleon-core. The
expected values are those of its case `hemt` (ngspice 42) with half the largest step
(`TMAX = 1e-11`):

    python3 tests/ngspice/double_pulse.py hemt

As it stands (`TMAX = 2e-11`) the script prints values that differ by up to 9·10⁻⁵.

The datasheet values of the case give exactly the model of the script: with
I_D = k·(V_GS − V_th)^α, k = 12, V_th = 1.8 V and α = 1.4 the two points of the transfer
characteristic are 12 A at 2.8 V and 12·2^1.4 A at 3.8 V; C_rss = C_GD, C_oss = C_GD + C_DS and
C_iss = C_GD + C_GS. The device has invented round values.

More cases (body diode with reverse recovery, 150 °C, threshold that falls with V_DS, capacitance at
the switching node) are tests of jouleon-core (`tests/circuit_detailed.rs`).

## Tolerance

Energies and peaks: 10⁻³. E_off is the integral of a power that rises and falls within 9.5 ns, and the
error control of the tool (`rel_tol` 10⁻⁵ of the solver) already gives 0.9·10⁻³ there: 2·10⁻³. The slope
dv/dt comes from a time difference of 4 ns to 5 ns, and the gate voltage is a rest of 0.23 V out of a
swing of 9 V, so the error control shows more there: 3·10⁻³. With 10⁻⁶ the test in jouleon-core meets 5·10⁻⁴ for all of them.

The case checks the solver and the way from the datasheet values to the result. How well a record
describes a real part is a different question, see the limits in the descriptions of the built-in
parts.
