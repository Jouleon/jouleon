# Example-project cases

The projects in [`examples/projects/`](../../../examples/projects/) as reference cases: tool
`evaluate_project`, `input.project` = the `.jouleon` file unchanged (each `oracle.py` asserts
that, so the copy cannot drift; edit both together). Expected values: the independent oracles
named in [`examples_oracle.py`](examples_oracle.py) and in the projects' README.

| Id | Study | Oracle |
|----|-------|--------|
| `examples/buck-inductor` | buck + inductor (format 5) | `topology/buck_oracle.py` + analytic inductor of `transient/buck-mode3-inductor-ccm` |
| `examples/half-bridge` | DC-DC half bridge | `topology/half_bridge_oracle.py` |
| `examples/b6-heatsink` | B6 on a shared heat sink, T_j-dependent IGBT | `topology/b6-shared-heatsink-tc/oracle.py` |

## Tolerance

rel 1e-6 for every non-zero value, abs 1e-12 W for zero losses: the fixed points of the core
(T_j and winding temperature, stop criterion 1e-6 K and below) and, for the inductor, the
harmonic truncation of the core (remainder ≤ 1e-6 of the ripple mean square, charged at
F_R((N+1)·f)). Observed at the time of writing: ≤ 5.6e-8 (inductor winding loss). A model or
mapping error (wrong thermal path, ρ20 in δ, missing ripple term, library part swapped) moves
values by percent.
