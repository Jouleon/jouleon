# control/buck-frequency-response

Status **`active`**: tool `circuit_frequency_response` (V3.17, jouleon/jouleon#427).

Synchronous buck from 48 V, 200 kHz, D = 0.25, L = 4.7 µH, C = 200 µF, 1.2 Ω load, both switches with r = 4 mΩ, no
dead time. Response of v(out) to the duty cycle of both switches from 100 Hz to 80 kHz.

## Expected values

One of the two switches always conducts and both have the same resistance, so the circuit is a linear filter behind
a source that jumps between V_in and 0. A small sine d·sin(ωt) compared with a sawtooth (natural sampling) moves
the falling edge of this source. The change is a train of narrow pulses with the area V_in·d·sin(ωt)·T_s, one per period
T_s, at the edges. At the frequency of the sine such a train has the component V_in·d without a delay, at every
frequency (the other components lie at n·f_sw ± f). The filter then gives

v_out/d = V_in·Z/(r + jωL + Z), Z = R ∥ 1/(jωC).

This equals the averaged model of the textbook (Erickson, Maksimović, *Fundamentals of Power Electronics*, 3rd ed.,
chapter 8). The tool does not use an averaged model: it takes the switched circuit in its periodic steady state.

## Tolerances

10⁻⁶ dB and 10⁻⁶°. The response is exact for the piecewise linear circuit, without a time step in it. What is left is the
off-state resistance r_off = 1 GΩ: it changes the circuit by r/r_off = 4·10⁻¹² of a value, about 10⁻¹⁰ dB.

The case does not depend on the duty cycle, because both switches have the same resistance. The tests of `jouleon-core`
(`tests/circuit_frequency_response.rs`) cover converters whose response depends on the operating point.
