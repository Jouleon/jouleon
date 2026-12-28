# Reference cases of the conducted emission (EMC)

Tool `conducted_emission` (`jouleon_core::emc`, `jouleon_io::emc`): disturbance voltage of a drawn
converter at an artificial network (LISN).

| Case | Checks |
|------|--------|
| `half-bridge-5uh` | Half bridge 400 V, 15 A, 100 kHz with real MOSFET edges at two 5 µH networks, 100 pF from the switching node to the reference: levels of line 1, line 2, common and differential mode at single harmonics, smallest margin to CISPR 11 class A |
| `mains-rectifier` | Tool `signal_analysis`: mains current of the example project `mains-rectifier.jouleon`: P, S, power factor, cos φ₁, Q₁, THD, harmonics 3 to 11 with their class D limits of IEC 61000-3-2. Expected values: own Runge-Kutta integration in `oracle.py`, 0.3 % |
| `radiated-cable` | Tool `radiated_emission`: field strength of cables with common-mode current and of a small loop at 1 m (bench), 3 m and 10 m (test site) from 30 to 300 MHz, lowest and highest case and the margin to UN R10 and CISPR 11 class A. Expected values: `oracle.py`, 0.1 dB |

## Derivation of `radiated-cable`

Jouleon adds up the complete field of short dipoles. `oracle.py` uses another formulation, the potentials
of the current and of its charge, E = −jωA − ∇Φ, with Gauss-Legendre quadrature, a gradient in closed form and
images in the ideal plane. The current along the cable is a standing wave (far end earthed or open) or
a travelling wave (matched), its largest value is the given one. A far end that is not open goes down to the plane or the floor.
The loop is a square of four wires with the same current everywhere. What the case leaves open (far end,
route, plane at 1 m) is calculated for every combination, and the lowest and the highest field are the expected
band. The limits are typed in again from UN R10 (05 series, 6.5.2.1) and from CISPR 11 class A. The tolerance of
0.1 dB covers the steps in which both programs scan the height of the antenna (1 m to 4 m) and the direction.

The case checks the field of a given current on an ideal, straight cable. It does not check how well that
describes a real setup: no measurement is compared.

## Derivation of `half-bridge-5uh`

[`tests/ngspice/conducted_emission.py`](https://github.com/jouleon/jouleon-core/blob/main/tests/ngspice/conducted_emission.py)
of jouleon-core writes the same circuit as an ngspice netlist, with the behavioural MOSFET model of
`double_pulse.py`, runs 21 periods and evaluates the last one: the Fourier integral is summed over
the straight lines between the time points of ngspice, V_CM = (V1 + V2)/2 and V_DM = (V1 − V2)/2 as
complex numbers, level = 20·log10(V_RMS/1 µV). It does not use jouleon-core. The expected values are
its output (ngspice 42):

    python3 tests/ngspice/conducted_emission.py

The input is the project `tests/data/v16_emc_half_bridge.jouleon` of jouleon-io, unchanged. All
values of the parts are invented. The margin is the limit of the standard (73 dBµV, quasi-peak, above
500 kHz) minus the level of ngspice.

## Tolerance

0.2 dB. A record of the library has 0.1 V instead of 0.2 V as the corner of the channel current near
the threshold, which shifts single levels by up to 0.15 dB; with the same corner jouleon-core and
ngspice agree within 0.05 to 0.15 dB. Half the largest time step of ngspice moves no level by more
than 0.01 dB.

The case checks the circuit, the edges and the spectrum. It does not check how well a drawing
describes a real converter: no measurement is compared.
