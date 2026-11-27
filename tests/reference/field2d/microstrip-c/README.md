# Microstrip capacitance and impedance, w/h = 1.9 (F4 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing tasks: P5-FEM-02 (solver), P5-FEM-05 (PCB/microstrip template).

The three microstrip cases (`microstrip-c-narrow` w/h = 0.2, `microstrip-c` w/h = 1.9, about 50 Ω,
`microstrip-c-wide` w/h = 8) span the catalogue range 0.1 ≤ w/h ≤ 10.

## Input

w = 1.9 mm, h = 1 mm, zero strip thickness, ε_r = 4.4 (generic FR-4-like value).

## Proposed tool interface

`field2d_capacitance`, `template: "microstrip"`, `geometry`: `width` w, `height` h (substrate),
`strip_thickness` (0: zero-thickness strip, the case of the formula); `materials.eps_r`.
Ground plane at the bottom, air above. The tool solves twice, with the substrate and with ε_r = 1,
and returns `c_matrix_f_per_m` = [[C']], `c_air_f_per_m` C'_air, `eps_eff` = C'/C'_air and
`z0_ohm` = 1/(c0·√(C'·C'_air)) (quasi-TEM).

## Derivation

Quasi-static: the line's phase velocity is c0/√ε_eff and Z0 = 1/(v·C') = 1/(c0·√(C'·C'_air)).
Hammerstad & Jensen, "Accurate models for microstrip computer-aided design", IEEE MTT-S Digest
1980, pp. 407–409, eqs. (2)–(4), u = w/h:

- Z01(u) = η0/(2π)·ln(F(u)/u + √(1 + (2/u)²)), F(u) = 6 + (2π − 6)·exp(−(30.666/u)^0.7528),
  η0 = μ0·c0 (air line, Z01 = 1/(c0·C'_air));
- ε_eff = (ε_r + 1)/2 + (ε_r − 1)/2·(1 + 10/u)^(−a·b),
  a = 1 + ln((u⁴ + (u/52)²)/(u⁴ + 0.432))/49 + ln(1 + (u/18.1)³)/18.7,
  b = 0.564·((ε_r − 0.9)/(ε_r + 3))^0.053;
- Z0 = Z01/√ε_eff, C'_air = 1/(c0·Z01), C' = ε_eff·C'_air.

Stated accuracy: Z01 better than 0.01 % for u ≤ 1000, ε_eff better than 0.2 % for ε_r ≤ 128 and
0.01 ≤ u ≤ 100.

## Tolerance

rel 2 % (physics-validation.md, "literature approximation formulas"): H-J itself 0.2 %; the FEM
sees the r^(−1/2) field singularity at the strip edges (P1 converges slower there) and a truncated
open domain. The template should place the outer boundary at least about 20·h away from the strip
in every direction, or use an open-boundary technique, so truncation stays below about 0.5 %.

## Oracle

`oracle.py` evaluates H-J and, independently, solves the same zero-thickness strip with a Galerkin
method of moments in the spectral domain (exact layered Green function
G(β) = 1/(ε0·|β|·(1 + ε_r·coth(|β|h))), 6 Chebyshev basis functions with the edge singularity;
Yamashita & Mittra, IEEE Trans. MTT 16 (1968) 251; Itoh & Mittra, IEEE Trans. MTT 21 (1973) 496).
It asserts MoM vs. H-J within 0.05 % (air) and 0.3 % (substrate).

## Values

C' = 1.21197e-10 F/m, C'_air = 3.64041e-11 F/m, ε_eff = 3.32922, Z0 = 50.218 Ω. MoM deviation from H-J: +0.016 % (substrate), +1.4e-6 (air).
