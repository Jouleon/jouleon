# Field probe: B of a round wire at points (F2/F3 planar)

Status **`active`**. Tool `field2d_extract_rl`, template `round_wire`, with `points`. First
case of the field probe (issue #308, package A1): the tool returns A_z and B at given points
for a loop current of 1 A, so `b_abs_t` is the coupling in T/A at a sensor position.

## Input

Copper σ = 5.8e7 S/m, a = 3 mm, coaxial return b = 30 mm (A = 0 on r = b), f = 0 and 1 kHz
(δ = 2.09 mm, a/δ = 1.43). Points: (5, 0) mm, (0, 8) mm and (−10.6, 10.6) mm in the air
(r = 5, 8, 14.99 mm), (1.5, 0) mm and (0, −2) mm inside the conductor.

## Derivation

Current phasor I = 1 A in +z (peak, e^{jωt}), so B = B_φ·φ̂ with φ̂ = (−y, x)/r.

- Outside (r ≥ a), every frequency: Ampère's law, B_φ = μ0·I/(2πr), in phase with I.
  r = 5 mm: 4.0000e-5 T; r = 8 mm: 2.5000e-5 T; r = 14.99 mm: 1.3342e-5 T.
- Inside, f = 0: uniform J, enclosed current I·r²/a², B_φ = μ0·I·r/(2πa²).
  r = 1.5 mm: 3.3333e-5 T; r = 2 mm: 4.4444e-5 T.
- Inside, f > 0: A_z solves ∇²A = jωμ0σ·A, so A ∝ J0(kr), k = (1 − j)/δ, and
  B_φ = −dA/dr ∝ J1(kr); Ampère's law at r = a fixes the factor:
  B_φ(r) = μ0·I/(2πa)·J1(kr)/J1(ka).
  1 kHz, r = 1.5 mm: |B| = 3.2027e-5 T (phase −21.7°); r = 2 mm: |B| = 4.2956e-5 T
  (phase −16.0°). The field inside lags the total current: it follows the current enclosed
  by r, and the current near the axis lags the current at the surface.

The tool returns peak phasors at every frequency of a template (`b_x_re_t`, `b_x_im_t`,
`b_y_re_t`, `b_y_im_t`; imaginary parts 0 at f = 0) and `b_abs_t` = √(|B_x|² + |B_y|²).

## Tolerance

The probe recovers the gradient by a quadratic fit to the nodal potentials
(`jouleon_fem2d::probe`). A point value moves with the position of the point in its triangle,
so the tolerance is the accuracy class of the probe at the default mesh, not the deviation at
these five points:

- air, at least 0.3·a away from the conductor surface: abs 0.75 % of |B| at the point for
  every component. The worst of 360 directions on the three radii is 0.29, 0.38 and 0.46 %;
  right at the surface the probe reaches 1.2 %
  (`crates/jouleon-fem2d/tests/probe_verification.rs`), which is why the points keep away
  from it;
- inside the conductor: abs 1 % of the surface field μ0·I/(2πa) = 6.667e-5 T at DC (worst
  of 360 directions on the two radii 0.70 %) and 2 % at 1 kHz (worst direction 1.38 %). The
  surface field is the scale because the local field goes to zero on the axis.

The points inside the conductor at 1 kHz fix the phase convention: a conjugated phase would
be off by 2·|Im B| = 2.4e-5 T, 18 times the tolerance of 1.33e-6 T.

Achieved (release, 9084 triangles): air within 0.10 % of the local field; inside within
0.23 % of the surface field at DC and 0.96 % at 1 kHz. One refinement: 0.02 %, 0.06 % and
0.28 %.

## Oracle

`oracle.py` evaluates the closed forms with SciPy's `jv`, asserts J1 against its power series
(1e-12) and that the inside solution meets μ0·I/(2πa) on the surface.
