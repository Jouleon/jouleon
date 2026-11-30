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
| `examples/user-component` | buck with an embedded component (format 7), **pending** | closed form in its `oracle.py` (stdlib only) |

## Warnings

`examples/buck-inductor` expects the DC-bias warning (V1-CORE-01): B_dc = L·I_out/(N·A_e)
= 11.25e-6·20/(10·50e-6) = 0.45 T against ΔB/2 = 11.25e-6·4/(2·5e-4) = 0.045 T, unipolar flux
(derivation in [`../magnetics/README.md`](../magnetics/README.md#dc-bias-of-the-buck-inductor-v1-core-01)).
Its core lies inside the example-ferrite fit range (B̂ = 0.045 T, f_eq 400 kHz and 133 kHz)
and the point is CCM, so that is its only warning; the runner checks the substring.

## `examples/user-component` (V1-IO-01, #167)

`examples/projects/user-component.jouleon` (format 7): the high side uses the embedded
component `example-user-si-100v`, the low side the built-in `example-si-100v`. The oracle
asserts that the embedded record carries exactly the built-in values (R_DS(on),25 = 4 mΩ,
TC 0.007 1/K, E_on/E_off = 60/40 µJ at 50 A, 50 V, Z_th,jc 0.15 + 0.35 K/W), so the result
must equal the built-in part: the device values of `examples/buck-inductor` and
`topology/buck-48v-12v-20a-si`, total **9.38530 W** (0.49984 + 7.5264 + 1.35906 W),
η = 240/(240 + 9.38530) = 0.962366. It solves the linear-TC junction fixed point in closed
form, T_j = (T_a + R·(P_sw + P_c0·(1 − 25α)))/(1 − R·P_c0·α), independently of the scipy
oracle used for the other buck cases (agreement 0 to 1 ulp).

Status **pending**: `evaluate_project` reads the project with `ProjectFile::from_json`, which
refuses embedded components ("read it as a ProjectDocument"). The task that moves the tools
to `ProjectDocument` (V1-AI-01) switches it to `active`; the values are not to be changed.
Until then `crates/jouleon-io/tests/golden.rs` checks the same equality through
`evaluate_document`.

## Tolerance

rel 1e-6 for every non-zero value, abs 1e-12 W for zero losses: the fixed points of the core
(T_j and winding temperature, stop criterion 1e-6 K and below) and, for the inductor, the
harmonic truncation of the core (remainder ≤ 1e-6 of the ripple mean square, charged at
F_R((N+1)·f)). Observed at the time of writing: ≤ 5.6e-8 (inductor winding loss). A model or
mapping error (wrong thermal path, ρ20 in δ, missing ripple term, library part swapped) moves
values by percent.
