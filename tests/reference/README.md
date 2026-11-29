# Reference cases

Validation cases with independently known results (closed form, literature, measurement, or a
reference solver). They run in CI through `crates/jouleon-ai/tests/reference_cases.rs`, which
calls each case's tool exactly as the AI assistant and the MCP server do.

Format and rules: [docs/agents/verification/reference-cases.md](../../docs/agents/verification/reference-cases.md).
Owner: the `physics-verifier` role.

| Folder | Content |
|--------|---------|
| `topology/` | Analytic converter loss cases (simulation mode 1) |
| `thermal/` | Z_th, Foster/Cauer, thermal networks |
| `transient/` | Phase 4 circuit simulation |
| `field2d/` | Phase 5 FEM cases (Bessel, slot, coax, toroid, microstrip, …) |
| `losses/` | Phase 5 magnetics losses (iGSE core loss, Dowell, copper TC, harmonic winding loss) |

## Cases

| Id | Status | Tool | Checks |
|----|--------|------|--------|
| `topology/buck-48v-12v-20a-si` | active | `buck_losses` | RMS split, linear E_sw scaling, T_j fixed point |
| `topology/buck-zero-ripple` | active | `buck_losses` | ΔI = 0: I_rms = I·√D, I·√(1 − D) (GaN) |
| `topology/buck-sic-reference-point` | active | `buck_losses` | P_sw = f·(E_on + E_off) at the datasheet point; D = 0.5 (SiC) |
| `topology/buck-zero-current` | active | `buck_losses` | I = 0: all losses 0, T_j = T_a |
| `topology/buck-forced-ccm-zvs` | active | `buck_losses` | negative valley current: ZVS turn-on, RMS with ΔI > 2I |
| `topology/buck-shared-heatsink` | active | `buck_thermal` | both switches on one heat sink: T_s = T_a + R_sa·ΣP, T_j per branch; P_out, efficiency |
| `topology/buck-runaway` | pending | `buck_losses` | R·P_c0·α ≥ 1 → error (`expect_error`) |
| `topology/half-bridge-dcdc-d05` | pending | `half_bridge_losses` | DC-DC half bridge, D = 0.5, buck mode: equal RMS currents, HS switches hard |
| `topology/half-bridge-dcdc-reverse` | pending | `half_bridge_losses` | DC-DC half bridge, I < 0 (boost mode): hard switching moves to the LS (mirror of the buck case) |
| `topology/b6-spwm-igbt` | active | `b6_losses` | IGBT/diode application-note formulas; diode recovery as `reverse_recovery_w` |
| `thermal/coupled-closed-form` | active | `buck_losses` (low side) | linear-TC fixed point, loop gain 0.40 |
| `thermal/foster-step` | pending | `thermal_impedance` | Z_th(t) of a Foster network, limits |
| `thermal/rc-step` | pending | `thermal_step_response` | single RC step response |
| `thermal/foster-cauer` | pending | `foster_to_cauer` | exact Cauer elements, R_th and Z_th(t) preserved |
| `thermal/shared-heatsink` | pending | `shared_heatsink_temperatures` | 2 devices on one sink, fixed losses |
| `thermal/shared-heatsink-coupled` | pending | `shared_heatsink_temperatures` | multi-device electro-thermal fixed point |
| `thermal/shared-heatsink-runaway` | pending | `shared_heatsink_temperatures` | coupled runaway (ρ = 1.34) → error (`expect_error`) |
| `transient/rc-step` | pending | `transient_simulate` | RC charging v_c(t), i_r(t), rel 1e-4 at dt = τ/100 |
| `transient/rl-step` | pending | `transient_simulate` | RL build-up i_l(t), v_l(t), rel 1e-4 at dt = τ/100 |
| `transient/rlc-ringdown` | pending | `transient_simulate` | series RLC ω_d and α (ringdown measure), rel 1e-3 |
| `transient/buck-ideal-ss` | pending | `periodic_steady_state` | ideal buck PSS: V_out, I_L, ΔI_L, ΔV with written error estimates |
| `transient/half-bridge-ss` | pending | `periodic_steady_state` | half bridge, R-L load to the midpoint: switch avg/RMS = triangle forms |
| `transient/energy-balance` | pending | `periodic_steady_state` | buck with R_on, R_L, ESR: P_in − P_out − Σ losses ≤ 1e-6·P_in |
| `transient/buck-mode1-vs-mode3` | pending | `periodic_steady_state` | example-si-100v buck: mode-3 losses and T_j = `buck_losses` |
| `field2d/laplace-manufactured` | pending | `field2d_convergence` | P1 Laplace, manufactured solution: L2 order 2, H1 order 1 |
| `field2d/bar-rdc` | pending | `field2d_current_flow` | F1 straight bar R = l/(σ·w·t) (P1-exact) |
| `field2d/coax-c` | pending | `field2d_capacitance` | F4 coax C' = 2πε/ln(b/a) |
| `field2d/plate-c` | pending | `field2d_capacitance` | F4 parallel plate, Neumann sides, C' = εw/d (P1-exact) |
| `field2d/plate-c-two-layer` | pending | `field2d_capacitance` | F4 two dielectric layers in series (interface condition) |
| `field2d/microstrip-c-narrow` | pending | `field2d_capacitance` | F4 microstrip w/h = 0.2 vs. Hammerstad–Jensen (MoM cross-check) |
| `field2d/microstrip-c` | pending | `field2d_capacitance` | F4 microstrip w/h = 1.9 (≈ 50 Ω) vs. Hammerstad–Jensen |
| `field2d/microstrip-c-wide` | pending | `field2d_capacitance` | F4 microstrip w/h = 8 vs. Hammerstad–Jensen |
| `field2d/two-conductor-cmatrix` | pending | `field2d_capacitance` | F4 Maxwell C matrix of rod, shell and ground (closed form) |
| `field2d/coax-l` | pending | `field2d_extract_rl` | F2 coax L' with thick outer conductor, DC R' |
| `field2d/toroid-l` | pending | `field2d_extract_rl` | F2 planar top view toroid L = μN²h/(2π)·ln(r2/r1) + winding layers |
| `field2d/coaxial-coils-m` | pending | `field2d_extract_rl` | F2 axisymmetric mutual inductance, Maxwell filament formula averaged |
| `field2d/round-wire-skin` | pending | `field2d_extract_rl` | F3 round wire Z'(ω), Bessel solution, a/δ up to 9.6 |
| `field2d/slot-conductor` | pending | `field2d_extract_rl` | F3 conductor in ideal slot, Field's R and L factors, ξ up to 9.6 |
| `field2d/dc-limit` | pending | `field2d_extract_rl` | f = 0 (static) and F3 at 1 Hz give the same tube R', L' |
| `field2d/proximity-two-wires` | pending | `field2d_extract_rl` | F3 two-wire loop R', exact multipole/Bessel series |
| `field2d/mesh-convergence-coax-c` | pending | `field2d_convergence` | order 2 and Richardson value of coax C' |
| `field2d/mesh-convergence-coax-l` | pending | `field2d_convergence` | order 2 and Richardson value of coax L' |
| `field2d/mesh-convergence-round-wire` | pending | `field2d_convergence` | order 2 and Richardson value of R_ac at 100 kHz |
| `field2d/round-wire-copper-loss` | pending | `field2d_rac_sweep` | F3 R_ac(f) at 12 harmonics → harmonic copper loss of a buck triangle current, rel 1 % (slow) |
| `losses/steinmetz-ige-sine` | pending | `magnetics_losses` | iGSE with sine B = Steinmetz k·f^α·B̂^β, k_i |
| `losses/igse-triangle` | pending | `magnetics_losses` | piecewise-linear iGSE, triangle B, D = 0.25 |
| `losses/dowell-foil` | pending | `magnetics_losses` | Dowell F_R(f), 4 foil layers, Δ = 1e-3 … 3 |
| `losses/copper-tc` | pending | `magnetics_losses` | R(T) with IEC 60028 copper, 120 °C |
| `losses/winding-harmonic-triangle` | pending | `magnetics_losses` | harmonic copper loss of a buck triangle, F_R ∝ √f above a corner, Hurwitz-zeta series |

The transient cases and the proposed tools `transient_simulate` and `periodic_steady_state` are
described in [`transient/README.md`](transient/README.md).
The 2D field cases, their proposed tools and shared conventions are described in
[`field2d/README.md`](field2d/README.md).
The magnetics loss cases and the proposed tools `magnetics_losses` and `field2d_rac_sweep` are
described in [`losses/README.md`](losses/README.md).

Tool names and fields of pending cases are proposals written before the tools exist. The PR that
adds a tool may rename fields (and then updates `input` and the JSON pointers of the case), but
never the physical inputs or the expected values; it switches the status to `active`.

## Oracles

`oracle.py` in a case folder recomputes the expected values independently (NumPy/SciPy, no
Jouleon) and compares them with `case.json`: exit code 0 when all agree, 1 otherwise.
Shared helpers: `oracle_util.py` (load, compare, report), `topology/buck_oracle.py` (buck from
first principles), `thermal/thermal_oracle.py` (state-space step responses, exact Foster→Cauer,
nodal solve), `transient/transient_oracle.py` (solve_ivp, exact periodic steady state of
piecewise-linear converters), `field2d/field2d_oracle.py` (field closed forms, radial/1D diffusion ODEs, microstrip
method of moments, two-wire series solution, a small P1 FEM for convergence checks),
`losses/magnetics_oracle.py` (iGSE by quadrature, Dowell by a 1D diffusion ODE, triangle
spectrum by Fourier quadrature, Hurwitz-zeta series). Run one with `python3 tests/reference/<id>/oracle.py`; packages:
`pip install numpy scipy` (pinned versions follow with `tests/oracle/requirements.txt`).

## Expected errors (`expect_error`, proposal)

Some physics must produce an error instead of a number (thermal runaway). Such cases set
`"expect_error": true` and an empty `expected` list. The current runner cannot check this yet,
so these cases are `pending`; proposed rule for the runner: the case passes if and only if the
tool returns an error.
