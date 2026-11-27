# Buck thermal runaway → error, not a number

Status **`active`**: the runner supports `"expect_error": true` (P1-AI-03): the case passes if and
only if the tool returns `Err`. `buck_losses` returns the core's `Error::NoConvergence` (the
iteration diverges and stops after 500 steps) as a tool error that names likely thermal runaway.

## Input

V_in = 48 V, V_out = 12 V, I = 40 A, ΔI = 0, f_sw = 20 kHz, T_a = 25 °C, two `example-si-100v`,
R_th,ca = 35 K/W (R_th,ja = 35.5 K/W).

## Derivation

Low side: pure conduction loss P(T) = P_c0·(1 + α(T − 25 °C)) with
P_c0 = (1 − D)·I²·R_25 = 0.75·1600·0.004 = 4.8 W, α = 0.007 1/K.

Heat balance T = T_a + R·P(T). The map T ↦ T_a + R·P(T) has slope k = R·P_c0·α. A stable fixed
point needs k < 1; the formal solution T = (T_a + R·P_c0·(1 − 25α))/(1 − k) is negative for
k > 1 and has no physical meaning, and the iteration diverges geometrically (factor k per step).

Here k = 35.5 · 4.8 · 0.007 = **1.1928 ≥ 1** → thermal runaway; the tool must return an error.
(High side for completeness: k = 35.5 · 1.6 · 0.007 = 0.398, stable; the low side decides.)

`oracle.py` reproduces the stability criterion (it raises for k ≥ 1).

## Tolerances

None (pass/fail on the error).
