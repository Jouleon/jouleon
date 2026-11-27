# Maxwell capacitance matrix of two conductors and ground (F4 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-02.

## Proposed tool interface

`field2d_capacitance`, `template: "concentric_shells"`, `geometry`: `r_inner` (rod), `r_shell_inner`,
`r_shell_outer` (shell), `r_ground` (outer boundary, grounded); `materials.eps_r_gap1` (rod–shell),
`eps_r_gap2` (shell–ground). Conductor order: 0 = rod, 1 = shell. Result `c_matrix_f_per_m`, the
Maxwell (short-circuit) matrix: Q_i = Σ_j C_ij·V_j.

## Input

Rod r = 1 mm; shell 2.0–2.5 mm; ground at 4 mm. Gap 1 ε_r = 2.1, gap 2 ε_r = 1.

## Derivation

Concentric geometry, so each gap is a coax capacitor:
C_ab = 2π·ε0·2.1/ln(2/1) = 1.6854755e-10 F/m, C_cd = 2π·ε0/ln(4/2.5) = 1.1836611e-10 F/m.
The rod sees only the shell (the shell screens it from ground). Excite one conductor at 1 V, the
other at 0 V, and collect the charges:

    C = [[ C_ab,   −C_ab        ],
         [ −C_ab,  C_ab + C_cd  ]]
      = [[ 1.6854755e-10, −1.6854755e-10 ],
         [ −1.6854755e-10, 2.8691366e-10 ]] F/m

Properties from the catalogue, all visible in this matrix: symmetric (reciprocity), diagonal > 0,
off-diagonal < 0, row sums ≥ 0 (row sum = capacitance to ground: 0 for the screened rod,
C_cd for the shell). The runner compares numbers only, so the properties are checked through the
four entries; a general (non-concentric) geometry would need a property check in the runner
(request in the PR).

## Tolerance

rel 0.5 % per entry (static FEM, default mesh, polygonal circles). The off-diagonal entries must be
extracted consistently with the diagonal (same charge or energy method); with the residual-charge
method the symmetry C01 = C10 holds to solver rounding even on a coarse mesh.

## Oracle

`oracle.py` integrates each gap's 1/C by quadrature and builds the matrix from the conductor
charges of the two excitations (nodal analysis); it asserts symmetry, signs and row sums.
