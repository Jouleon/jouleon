# Proximity effect, two parallel round wires (F3 planar)

Status **`active`** since P5-FEM-04 / P5-AI-04: the tool `field2d_extract_rl` runs `jouleon_fem2d::templates::two_wire` (A = 0 on a circle of radius 40·d; F3 planar, P1, A_z with an imposed total current per solid conductor, complex COCG solve, skin-depth graded mesh). Written as `pending` in P5-VER-01.

## Proposed tool interface

`field2d_extract_rl`, `template: "two_wire"`, `geometry`: `radius` a, `distance` d (centre to
centre); `materials`; `frequencies`. Currents +I and −I (circuit constraint per conductor), open
space. Result `results[k].r_ohm_per_m`: loop resistance (both wires) per unit length.

## Input

Copper, a = 1 mm, d = 3 mm (gap 1 mm), f = 10, 100, 400 kHz (a/δ = 1.51, 4.79, 9.57).

## Reference solution (replaces "FEMM reference numbers" in the catalogue)

Exact 2D series solution, implemented in `field2d_oracle.two_wire_series`: inside each wire
A = C + Σ c_n·J_n(kr)·cos nθ (k = (1 − j)/δ); outside, the multipole fields of both wires
a0·ln r + Σ a_n·r^(−n)·cos nθ, with the other wire's field re-expanded around each wire
(ln(d − w) and (d − w)^(−n) as power series in w = r·e^(iθ)). Continuity of A and ∂A/∂r on each
surface gives a linear system for the multipole coefficients; the odd mirror symmetry halves it.
The loss per wire is P' = ∫|J|²/(2σ) dA with J = −jωσ·Σ c_n·J_n(kr)·cos nθ. 40 terms; 60 terms
change the result by less than 1e-15 (convergence like (a/d)^(2n)).

| f | a/δ | R' (Ω/m) | R'/R'_dc | R'/(2·R'_isolated) |
|---|-----|----------|----------|--------------------|
| 10 kHz | 1.51 | 1.318198e-2 | 1.2010 | 1.0913 |
| 100 kHz | 4.79 | 3.634081e-2 | 3.3109 | 1.2439 |
| 400 kHz | 9.57 | 7.139178e-2 | 6.5042 | 1.2893 |

R'_dc = 2/(σπa²) = 1.09760e-2 Ω/m. Checks in the oracle: wires 1 m apart reproduce two isolated
Bessel wires (deviation < 5e-6, ≈ 2(a/d)²); at a/δ = 96 the proximity factor approaches the
δ → 0 limit (d/2a)/√((d/2a)² − 1) = 1.3416 within 0.4 %; the factor rises monotonically with
frequency and stays below that limit.

## Tolerance

rel 1 % (FEM eddy current up to a/δ = 10). The open domain must be truncated far enough: the
far field of the pair is a line dipole (A ~ 1/R), so a boundary at 20·d changes the near field by
about (d/2R)² ≈ 1e-3 relative or less. The 1 mm gap needs the δ-resolution on the facing sides,
where the current crowds.

## Oracle

`oracle.py` recomputes the series with 60 terms (the case used 40) and runs the limit checks.
FEMM numbers could be added later as a third opinion; they are not needed for an exact reference.
