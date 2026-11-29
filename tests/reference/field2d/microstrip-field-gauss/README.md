# Microstrip field map: Gauss's law

Status **`pending`** until BETA-FEM-01 (#147, scope 2) and BETA-AI-01 (#149). Written test
first in BETA-VER-01 (#148).

## Proposed interface

`field2d_field_map` gains `physics: "electrostatic"` for the F4 templates (here `microstrip`,
geometry and materials as `field2d_capacitance`), `voltage` (strip potential in V against the
ground plane, default 1) and `quantity: "potential"` (φ in V) or `"field"` (|E| in V/m). The
result adds `gauss`, computed in `jouleon-fem2d` (no arithmetic in the tool):

- `gauss.charge_c_per_m`: Q' = ∮ D·n ds over a closed contour around the strip (C/m),
- `gauss.c_f_per_m`: C' extracted from the same solve (energy or charge definition, F/m),
- `gauss.mismatch`: Q'/(C'·V) − 1 (dimensionless).

The implementing PR may rename these; the values stay.

## Input and derivation

The geometry of [`microstrip-c`](../microstrip-c/): zero-thickness strip w = 1.9 mm on
h = 1 mm, ε_r = 4.4, ground below, air above; V = 5 V.

Gauss's law: the free charge on the strip is the flux of D through any closed contour that
encloses it and nothing else, Q' = ∮ ε·E·n ds, and by the definition of capacitance Q' = C'·V.
With the method-of-moments C' (spectral-domain Galerkin, exact layered Green function, edge
singular basis; see `microstrip-c/README.md`), C' = 1.2121647e-10 F/m (H-J 1.2119708e-10,
+0.016 %), so Q' = **6.0608233e-10 C/m**.

## Tolerance

- `mismatch` abs **0.01** (acceptance of #147: within 1 % of the extracted C'). For the exact
  field it is 0; for P1 the flux through a contour of element edges/midpoints converges with the
  field, and the energy C' with its square, so the difference is the FEM field error near the
  r^(−1/2) strip edges plus the contour quadrature.
- `charge_c_per_m` and `c_f_per_m` rel **2 %**, as `microstrip-c` (FEM at the default mesh with
  the edge singularity and a truncated open domain; the MoM reference is good to ~1e-4).

## Oracle

`oracle.py` recomputes C' by MoM, asserts H-J agreement (≤ 0.3 %) and returns C'·V.
