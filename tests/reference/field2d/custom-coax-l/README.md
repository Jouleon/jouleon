# Coax inductance from a free geometry model (F2, custom)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_extract_rl`, template `custom`
(V12-FEM-03 / V12-AI-01), f = 0. Acceptance 1 of issue #183 (L').

## Input

Three nested circles: `core` copper r = 0.8 mm, `gap` air to 2.5 mm, `shield` copper to 3 mm
(nesting makes `gap` a hole of `shield` and `core` a hole of `gap`); coil `line` = `core`
(positive) + `shield` (negative), both solid; Dirichlet A = 0 on the shield's outer surface.
Dimensions differ from the template case `field2d/coax-l` on purpose.

## Derivation

As `field2d/coax-l`: Ampère H(r) = I_enc/(2πr) with uniform DC current density,
L' = 2W'/I²:

L' = μ0/(8π) + μ0/(2π)·ln(b/a) + μ0/(2π)·[c⁴·ln(c/b)/(c² − b²)² − (3c² − b²)/(4(c² − b²))]
   = 5.0000e-8 + 2.2788e-7 + 1.3289e-8 = 2.91174·10⁻⁷ H/m,

R' = 1/(σπa²) + 1/(σπ(c² − b²)) = 8.5747 + 1.9961 = 10.5708 mΩ/m.

## Tolerance

rel 0.5 % (issue #183: 0.5 %). L' is an energy quantity with O(h²) error; R' depends only on
the meshed conductor areas (polygon error ≈ 1e-4).

Achieved (release, V12-VER-01): L' −0.048 %, R' +0.008 %.

## Oracle

`oracle.py` integrates μ0·H²·2πr by quadrature and asserts the closed form (1e-11).
