# Field probe: B of a go and return wire at sensor positions (free geometry model)

Status **`active`**. Tool `field2d_extract_rl`, template `custom`, with `points`. The use
case behind the field probe (issue #308, package A1): how much field per ampere a magnetic
current sensor sees next to a cable with go and return conductor (NILM Feldlabor, "Kabel
L + N").

## Input

Two copper wires, radius a = 0.9 mm (2.5 mm²), centres at (∓3.5, 0) mm: `go` carries +1 A,
`return` −1 A (one coil). Air inside a circular flux wall A = 0 of radius R = 20 mm,
`max_element_size` 0.5 mm. f = 0 and 50 Hz. Sensor positions (0, 5) mm, (10, 0) mm,
(6, 8) mm and (0, −12) mm.

## Derivation

f = 0: the current density in each wire is uniform, so outside the wire its field is that of
a line current on the axis (Ampère's law, rotational symmetry of the single wire). The wall
A = 0 on r = R is met by one image per line current: −I at c·R²/|c|² for a current I at c
(inversion in the circle; A = −μ0·I/(2π)·ln d of the pair is constant on the circle because
the ratio of the distances to c and to its image is constant there). The images sit at
(∓114.3, 0) mm. With Δ the vector from a line current to the point,

  B = Σ μ0·I/(2π·|Δ|²)·(−Δ_y, Δ_x),   A_z = −Σ μ0·I/(2π)·ln|Δ| − A_wall.

| Point (mm) | B_x (T) | B_y (T) | \|B\| (T) | without wall \|B\| (T) |
|------------|---------|---------|-----------|------------------------|
| (0, 5) | 0 | 3.409e-5 | 3.409e-5 | 3.758e-5 |
| (10, 0) | 0 | −1.948e-5 | 1.948e-5 | 1.595e-5 |
| (6, 8) | 1.238e-5 | 1.71e-6 | 1.249e-5 | 1.345e-5 |
| (0, −12) | 0 | 5.498e-6 | 5.498e-6 | 8.960e-6 |

The wall changes the open-space field by −39 to +22 %, so the case checks the boundary too.

f = 50 Hz: δ = 9.35 mm, a/δ = 0.096. The skin effect does not change the field outside a
wire (rotational symmetry). The proximity effect adds a dipole to each wire: a cylinder in a
transverse field B0 reacts with the relative dipole strength |J2(ka)/J0(ka)| ≈ (a/δ)²/4 =
2.3e-3, in quadrature with the current, and its field at the distance d is B0·a²/d² times
that. B0 at a wire axis is 2.51e-5 T (the other wire and the images), and the sensor
positions are at least d = 6.1 mm from a wire axis, so the change is at most 1.1e-4 of |B|
at the point in the imaginary part and of second order in the real part. Expected at 50 Hz:
the DC field, in phase (imaginary parts 0 within the tolerance). The case therefore does not
test the phase convention (the effect is 300 times smaller than the tolerance);
[`probe-round-wire-b`](../probe-round-wire-b/README.md) does, with its points inside the
conductor at 1 kHz.

## Tolerance

Accuracy class of the probe in air away from a conductor surface, as in
[`probe-round-wire-b`](../probe-round-wire-b/README.md): abs 0.75 % of |B| at the point for
every component (the sensor positions are more than five wire radii from a wire axis);
A_z abs 0.3 % of the largest |A_z| of the points. The 50 Hz bound above (1.1e-4) is far
inside it.

Achieved (release, 22 162 triangles): B components within 0.22 % of |B|, A_z within
0.03 %. One refinement: 0.12 % and 0.01 %.

## Oracle

`oracle.py` sums the line currents and images, asserts A constant on the wall (five angles)
and B against central differences of A_z.
