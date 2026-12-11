# Field probe: potential and E in a coaxial capacitor at points (F4 planar)

Status **`active`**. Tool `field2d_capacitance`, template `coax`, with `points` and
`voltages`. Electric part of the field probe (issue #308, package A1): the tool returns φ and
E = −∇φ at given points for the conductors at the given voltages.

## Input

Inner conductor a = 1 mm at 12 V, outer conductor b = 5 mm at 0 V, ε_r = 2.2. Points
(1.6, 0) mm, (0, 2.5) mm and (−2.6, 2.6) mm (r = 1.6, 2.5, 3.677 mm).

## Derivation

Gauss's law around the inner conductor with the line charge q' = C'·V, C' = 2πε/ln(b/a):
E_r(r) = q'/(2πεr) = V/(r·ln(b/a)), pointing away from the inner conductor (it is positive),
and φ(r) = ∫_r^b E_r dr = V·ln(b/r)/ln(b/a). ε cancels: the field of a homogeneous coax does
not depend on the dielectric. ln(b/a) = ln 5 = 1.60944.

| r (mm) | φ (V) | E (V/m) |
|--------|-------|---------|
| 1.6 | 8.4956 | 4660.0 |
| 2.5 | 5.1681 | 2982.4 |
| 3.677 | 2.2916 | 2027.8 |

## Tolerance

Accuracy class of the probe at the default mesh (`jouleon_fem2d::probe`), measured over
2880 points in `crates/jouleon-fem2d/tests/probe_verification.rs`; a point value moves with
the position of the point in its triangle, so the tolerance is the class, not the deviation
at these three points.

- E: abs 2 % of E at the point for every component. Measured worst point 2.0 % for
  r < 1.5·a (the curvature of φ next to the inner conductor limits the quadratic fit) and
  1.2 % further out.
- φ: abs 0.5 % of the applied voltage, 0.06 V. This is the P1 interpolation error of the
  potential, h²/8·|φ''| with φ'' = V/(r²·ln(b/a)): 0.4 % of V at r = 1.4 mm for the element
  size h ≈ 0.28 mm of the default mesh (measured worst point 0.34 %; worst of 360 directions on
  the radius 1.6 mm of the first point 0.35 %).

Achieved (release, 8478 triangles): E components −0.41 … +0.57 % of the local field, φ within
0.08 % of V. One refinement: E within 0.26 %, φ within 0.03 % of V.

## Oracle

`oracle.py` computes E from the line charge, asserts that its line integral over the gap is V
(quadrature, 1e-12) and takes φ from the quadrature of E from the point to the outer
conductor, asserted against the logarithm.
