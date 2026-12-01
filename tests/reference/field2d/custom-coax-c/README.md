# Coax capacitance from a free geometry model (F4, custom)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_capacitance`, template `custom`.
Acceptance 1 of issue #183 (C').

## Input

Three nested circles: `core` r = 0.5 mm (electrode at 1 V), `dielectric` PE ε_r = 2.25 to
1.75 mm, `shield` to 2 mm (ground electrode). The electrodes are perfect conductors; the field
lives in the dielectric only.

## Derivation

Gauss's law, E(r) = λ'/(2π·ε·r) between a and b, V = λ'/(2πε)·ln(b/a):

C' = 2π·ε0·ε_r/ln(b/a) = 99.9177 pF/m (ε0 = 8.8541878128e-12 F/m, CODATA 2018),

stored energy at 1 V W' = C'/2 = 49.9588 pJ/m.

## Tolerance

rel 0.5 % (issue #183). Energy quantity, O(h²) on the default mesh; the inscribed polygons of the
electrode circles shift C' by about (2π/n)²/6 relative.

Achieved (release, V12-VER-01): C' +0.015 %, W' +0.015 %.

## Oracle

`oracle.py` evaluates the closed form and checks W' = ∫ε·E²/2 dA by quadrature (1e-11).
