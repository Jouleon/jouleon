# Mesh convergence: coax inductance

Status **`active`** (task P5-AI-05, issue #69): `field2d_convergence` runs the tool with `refinements` 0, 1, 2 (uniform red refinements of the default mesh, h, h/2, h/4; new vertices on the circles are moved onto the true circle, `jouleon_fem2d::templates::refine_uniform_on_circles`). Inputs and expected values are unchanged.

## Proposed tool interface

`field2d_convergence` with `tool`, `input` (that tool's input, here the `coax-l` case), `quantity`
(JSON pointer into that tool's result) and `levels: 3`. The tool runs the extraction on the
default mesh and on two uniform refinements (h, h/2, h/4; new boundary nodes on the true curves)
and returns `observed_order` p = log2((Q_h − Q_h/2)/(Q_h/2 − Q_h/4)) and the Richardson value
`extrapolated` = Q_h/4 + (Q_h/4 − Q_h/2)/(2^p − 1).

## Expected values

P1 theory: the energy-norm error is O(h), so energy-type quantities (C' = ∫ε|∇φ|², L' = 4W/I²,
R' = 2P/I²) converge at O(h²); the polygon error of the curved boundaries is O(h²) as well.
`observed_order` = 2. The extrapolated value removes the leading O(h²) term and must match the
closed form of the `coax-l` case: `extrapolated` = L' = 3.0287129e-7 H/m (three-term closed form, see `coax-l`).

## Tolerance

`observed_order` abs 0.2 (physics-validation.md, P1 order ± 0.2; pre-asymptotic part at the
default mesh). `extrapolated` rel 0.1 %: after Richardson the remainder is O(h³)…O(h⁴); the
oracle's own FEM lands within 1.5e-5 of the closed form already from a coarse start. An
extrapolated value that misses by about the size of the first-level error usually means the
refinement did not re-sample the curved boundary (the result then converges to the polygon).

## Oracle

`oracle.py` runs its own P1 solver on structured polar meshes (levels 1, 2, 4) and asserts an
observed order within 0.1 of 2 and the extrapolated value within 5e-4 of the closed form: values 2.81515e-7, 2.97400e-7, 3.01495e-7 H/m, p = 1.956, extrapolated +1.5e-5.
It then returns the theory value 2 and the closed form.
