# transient/thyristor-half-wave-rl

Status **`active`**: tool `transient_simulate` with the element `thyristor` (V3.17, jouleon/jouleon#426).

A 50 Hz sine v = 325 V·sin θ (θ = ωt) feeds R = 10 Ω and L = 30 mH through one ideal thyristor with the firing
angle α = 60°.

## Expected values

With Z = R + jωL and φ = atan(ωL/R), the current from the firing at α is the forced sine plus the free part
that makes it start at zero (Mohan, Undeland, Robbins, *Power Electronics*, 3rd ed., section 6-2; half-wave
controlled rectifier with inductive load):

i(θ) = V̂/|Z|·[sin(θ − φ) − sin(α − φ)·exp(−(θ − α)/tan φ)]

It ends at its next zero β (found with Brent's method). From β the thyristor blocks the negative source voltage
until θ = 2π, so the hold-off time is (2π − β)/ω. It is longer than t_q = 150 µs, so there is no violation.
`oracle.py` checks the closed form with a numerical integration of L·di/dt = v − R·i. The last two samples lie in
the second period: 25 ms repeats 5 ms, 30 ms repeats 10 ms.

## Tolerances

- Current: 0.1 mA of about 20 A. The trapezoidal rule with steps of 10 µs has a relative error of ω²·dt²/12 ≈ 10⁻⁶.
- Hold-off time: 10⁻⁵ relative (76 ns). It ends at a zero crossing of the source, interpolated between two steps, and starts at
  the end of the current. An error of 10⁻⁶·20 A there moves the instant by 20 µA/(di/dt ≈ 7 A/ms) = 3 ns.
