# Example-project cases

The projects in [`examples/projects/`](../../../examples/projects/) as reference cases: tool
`evaluate_project`, `input.project` = the `.jouleon` file unchanged (format 11 with the stored template schematic; the formats named in the table are those of the study sections) (each `oracle.py` asserts
that, so the copy cannot drift; edit both together). Expected values: the independent oracles
named in [`examples_oracle.py`](examples_oracle.py) and in the projects' README.

| Id | Study | Oracle |
|----|-------|--------|
| `examples/buck-inductor` | buck + inductor (format 5) | `topology/buck_oracle.py` + analytic inductor of `transient/buck-mode3-inductor-ccm` |
| `examples/half-bridge` | DC-DC half bridge | `topology/half_bridge_oracle.py` |
| `examples/b6-heatsink` | B6 on a shared heat sink, T_j-dependent IGBT | `topology/b6-shared-heatsink-tc/oracle.py` |
| `examples/user-component` | buck with an embedded component (format 7), active | closed form in its `oracle.py` (stdlib only) |
| `examples/buck-drive-cycle` | format 8, mode 1 at the base point, shared heat sink with R_DS(on)(T_j), active | `topology/buck_oracle.py` + two-unknown heat balance of the sink (`examples_oracle._buck_shared_sink`) |
| `examples/buck-optimizer` | format 8, mode 1 at f_sw = 50 kHz with L = 10 µH (ΔI = 18 A), active | `topology/buck_oracle.py` |
| `examples/buck-inductor-design` | format 8, mode 1 + stored inductor loss balance (F_R ≡ 1, 15 K/W), active | `topology/buck_oracle.py` + iGSE / ρ(T) winding (`examples_oracle._inductor_ac_none`) |
| `examples/buck-drive-cycle-mission` | mode 4 of the drive-cycle example through `load_profile_simulate` (`max_points` above the 601 samples, so `series` holds every recorded sample) | quasi-static junctions + sink ODE (solve_ivp), see below |

## Warnings

`examples/buck-inductor` expects the DC-bias warning (V1-CORE-01): B_dc = L·I_out/(N·A_e)
= 11.25e-6·20/(10·83e-6) = 0.271 T against ΔB/2 = 11.25e-6·4/(2·8.3e-4) = 0.0271 T, unipolar flux
(derivation in [`../magnetics/README.md`](../magnetics/README.md#dc-bias-of-the-buck-inductor-v1-core-01)).
Its core lies inside the example-ferrite fit range (ΔB/2 = 0.0271 T, f_eq 400 kHz and 133 kHz),
the peak flux density 11.25e-6·22/(10·83e-6) = 0.298 T is below B_sat = 0.440 T at 62.4 °C, and the
point is CCM, so that is its only warning; the runner checks the substring. (Until 3.15.1 the core
had A_e = 50 mm² and saturated, #454.)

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

Status **active** since V1-AI-01: `evaluate_project` reads the project as a
`ProjectDocument` and evaluates it with `evaluate_document`; the values were not changed.
`crates/jouleon-io/tests/golden.rs` checks the same equality through `evaluate_document`.

## Tolerance

rel 1e-6 for every non-zero value, abs 1e-12 W for zero losses: the fixed points of the core
(T_j and winding temperature, stop criterion 1e-6 K and below) and, for the inductor, the
harmonic truncation of the core (remainder ≤ 1e-6 of the ripple mean square, charged at
F_R((N+1)·f)). Observed at the time of writing: ≤ 5.6e-8 (inductor winding loss). A model or
mapping error (wrong thermal path, ρ20 in δ, missing ripple term, library part swapped) moves
values by percent.

## V2.0 example projects (V20-VER-01, #201)

`evaluate_project` evaluates only the base operating point: the load profile, optimizer
settings and magnetics design inputs of the format-8 examples do not enter it (their own cases:
`examples/buck-drive-cycle-mission`, `optimize/buck-f-sw-isothermal`, `magnetics/design-*`).
Results (all rel 1e-6 as above):

- `buck-drive-cycle`: T_j 40.640 / 35.295 °C, T_sink 34.262 °C, total 9.2624 W, η 0.96284.
- `buck-optimizer`: ΔI = 36·0.25/(10 µH·50 kHz) = 18 A; T_j 49.483 / 48.076 °C, total 7.0233 W.
- `buck-inductor-design`: devices as `buck-inductor`; inductor P_core 29.75 mW (ΔB from the
  voltages, A_e 83 mm²), P_w 7.522 W at T_w = 153.28 °C (R_dc,20 = 12.3 mΩ, no AC factor,
  15 K/W). Note: the stored loss balance (F_R ≡ 1, 153 °C) and the design inputs of the same
  file (Dowell F_R = 3.3, McLyman 130 °C, `magnetics/design-ee-gapped-fringing`) describe the same
  inductor with different models; J_rms = 25.5 A/mm² in 1 mm wire.

### `examples/buck-drive-cycle-mission`

Run by `load_profile_simulate` with `max_points` 100000 (more than the 601 recorded samples,
so no decimation): T_j at sample k is `/series/t_j_c/<device>/k`, T_j,max and the loss energy
are `/devices/<device>/t_j_max_c` and `/energy_j`.

Oracle: losses from the buck closed forms (checked against `buck_oracle.compute`), junctions
quasi-static on the sink (Z_th,jc τ = 0.2 ms and 5 ms ≪ h = 0.5 s: residue e^(−100) per step),
C_s·dT_s/dt = ΣP − (T_s − T_a(t))/R_sa with linear load current and ambient, solve_ivp DOP853
rtol 1e-11 segment by segment. T_j at a sample uses the operating point of the step midpoint
(the documented time grid of `core::mission`). Tolerances: T_j abs 0.02 K (sink ZOH and the
explicit loss/temperature coupling give mK-level differences); energy rel 2e-4: the explicit
coupling (losses at the step-start T_j) has a first-order bias
|δE_k| ≈ (h/2)·Σ_n B_k·|T_n − T_(n−1)| (B_k = ∂P_k/∂T_j), printed by the oracle: 7.5e-6 (HS),
8.0e-5 (LS). Scratch harness through `jouleon_io::evaluate_mission`: T_j within 2.3 mK, energy
−4.5e-6 (HS), −8.4e-5 (LS).
