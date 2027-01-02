# Reference cases

Validation cases with independently known results (closed form, literature, measurement, or a
reference solver). They run in CI through `crates/jouleon-cli/tests/reference_cases.rs`, which
calls each case's tool exactly as the AI assistant and the MCP server do.

Format and rules: [docs/agents/verification/reference-cases.md](../../docs/agents/verification/reference-cases.md).
Owner: the `physics-verifier` role.

| Folder | Content |
|--------|---------|
| `topology/` | Analytic converter loss cases (simulation mode 1) |
| `thermal/` | Z_th, Foster/Cauer, thermal networks |
| `transient/` | Phase 4 circuit simulation |
| `transformer/` | Multi-winding transformer element (V2.3 wave 0) through `schematic_simulate` (V23-VER-02) |
| `field2d/` | Phase 5 FEM cases (Bessel, slot, coax, toroid, microstrip, …) |
| `losses/` | Phase 5 magnetics losses (iGSE core loss, Dowell, copper TC, harmonic winding loss) |
| `magnetics/` | Magnetics checks beyond `losses/`: Steinmetz fit range at the iGSE segment equivalent frequencies (P6-CORE-01), DC-bias warning of the buck inductor (V1-CORE-01), saturation warning against the B_sat(T) table and the structured `warning_details` (#170), magnetics designer (V20-VER-01, tool `magnetics_design`, actions evaluate and propose) |
| `mission/` | Simulation mode 4: transient thermal integrator, periodic load, energy balance, ASTM E1049 rainflow (V20-VER-01, tools `simulate_mission`, `rainflow`) |
| `optimize/` | Optimizer closed forms (V20-VER-01, tool `optimize_design`) |
| `library/` | Datasheet import: `propose_component` unit conversion and plausibility (P6-LIB-01); fictional fixture values only |
| `examples/` | The example projects of `examples/projects/` through `evaluate_project` |
| `measurement/` | Measurement-chain blocks (#308 A4, tool `measurement_chain`): sensor pole, sinc filter, aliasing, quantisation, noise |
| `control/` | Digital controller design (3.8, tool `controller_design`): crossover, margins and load-step answer of given gains; frequency response of a switched converter (3.17, tool `circuit_frequency_response`) |
| `emc/` | Conducted emission (3.12, tool `conducted_emission`): levels at an artificial network against ngspice; frequency response of an EMC filter (3.13, tool `emc_filter_response`) against its closed form; harmonics and power of a mains current (3.14, tool `signal_analysis`); field strength of a cable (3.15, tool `radiated_emission`) |
| `switching/` | Real switching edges (3.9, tool `double_pulse_test`): energies, slopes and peaks of a double pulse against ngspice |

## Cases

| Id | Status | Tool | Checks |
|----|--------|------|--------|
| `topology/buck-48v-12v-20a-si` | active | `buck_losses` | RMS split, linear E_sw scaling, T_j fixed point |
| `topology/buck-zero-ripple` | active | `buck_losses` | ΔI = 0: I_rms = I·√D, I·√(1 − D) (GaN) |
| `topology/buck-sic-reference-point` | active | `buck_losses` | P_sw = f·(E_on + E_off) at the datasheet point; D = 0.5 (SiC) |
| `topology/buck-zero-current` | active | `buck_losses` | I = 0: all losses 0, T_j = T_a |
| `topology/buck-forced-ccm-zvs` | active | `buck_losses` | negative valley current: ZVS turn-on, RMS with ΔI > 2I |
| `topology/buck-shared-heatsink` | active | `buck_thermal` | both switches on one heat sink: T_s = T_a + R_sa·ΣP, T_j per branch; P_out, efficiency |
| `topology/buck-runaway` | active | `buck_losses` | R·P_c0·α ≥ 1 → error (`expect_error`) |
| `topology/boost-12v-48v-5a-sync` | active | `evaluate_project` | synchronous boost, CCM: D = 0.75, I_L,rms² = I_L² + ΔI²/12, hard Q at V_out, rectifier ZVS (V23-CORE-02) |
| `topology/boost-dcm-diode` | active | `evaluate_project` | diode boost in DCM: D from M = (1 + √(1 + 4D²/K))/2, Q turn-off at i_pk, no recovery (V23-CORE-02) |
| `topology/half-bridge-dcdc-d05` | active | `half_bridge_losses` | DC-DC half bridge, D = 0.5, buck mode: equal RMS currents, HS switches hard |
| `topology/half-bridge-dcdc-reverse` | active | `half_bridge_losses` | DC-DC half bridge, I < 0 (boost mode): hard switching moves to the LS (mirror of the buck case) |
| `topology/buck-ripple-from-l` | active | `buck_losses` | ΔI from L: (V_in − V_out)·D/(L·f_sw) = 3 A at L = 15 µH, then mode-1 losses (BETA-CORE-01) |
| `topology/buck-ripple-from-l-inconsistent` | active | `buck_losses` | L and i_ripple both given and different → error (`expect_error`) |
| `topology/b6-spwm-igbt` | active | `b6_losses` | IGBT/diode application-note formulas; diode recovery as `reverse_recovery_w` |
| `topology/b6-shared-heatsink` | active | `b6_thermal` | B6 of `b6-spwm-igbt` with all 12 devices on one heat sink at 40 °C: T_s = T_a + R_sa·P_total, T_j = T_s + (R_jc + R_cs)·P_device |
| `topology/b6-shared-heatsink-tc` | active | `b6_thermal` | B6, 16 kHz, library IGBT `example-igbt-1200v-100a` on one heat sink at 45 °C, different IGBT and diode paths: every loss at its own T_j (≈ 125 °C), electro-thermal steady state |
| `topology/boost-ccm-sync` | active | `boost_losses` | synchronous boost CCM: D = 0.75, triangle RMS, signed switching currents (V23-VER-02) |
| `topology/boost-forced-ccm-zvs` | active | `boost_losses` | valley −1 A: low-side ZVS turn-on, high side hard turn-off |
| `topology/boost-dcm-diode-verifier` | active | `boost_losses` | DCM with boost diode: D = √(K·M(M − 1)) = 0.53033 (input `l`) |
| `topology/dab-sps-matched` | active | `dab_losses` | P = nV₁V₂φ(π − \|φ\|)/(2π²fL) = 7407.4 W, both bridges ZVS |
| `topology/dab-sps-light-load-zvs-loss` | active | `dab_losses` | d = 0.75 at φ = π/12: secondary turns on hard at +5.56 A |
| `topology/dab-sps-reverse-power` | active | `dab_losses` | φ = −π/4: P = −7500 W, signs flip |
| `topology/dab-sps-zvs-boundary` | active | `dab_losses` | φ = π/8 = (π/2)(1 − d) at d = 0.75: secondary commutates 0 A, switching loss 0 (V23-VER-02 part 2) |
| `topology/full-bridge-psfb-no-leakage` | active | `full_bridge_losses` | PSFB, L_lk = 0: D = nV_out/V_in, circulating current, leading/lagging leg currents |
| `topology/full-bridge-psfb-duty-loss` | active | `full_bridge_losses` | PSFB, L_lk = 5 µH: exact duty loss 0.022609, lagging-leg ZVS energy (exact interval solution since V23-CORE-08; V23-VER-02 part 2) |
| `topology/full-bridge-psfb-duty-loss-zero-ripple` | active | `full_bridge_losses` | PSFB, L_lk = 5 µH, ΔI = 0: ΔD = 4fL_lkI/(nV_in) = 0.025 exact, commutation ramp in RMS and rectifier overlap (V23-VER-02 part 2) |
| `topology/flyback-ccm` | active | `flyback_losses` | M = D/(n(1 − D)), D = 1/3, magnetizing ripple |
| `topology/flyback-dcm` | active | `flyback_losses` | DCM: M = D/√K, D = 0.228218 |
| `topology/flyback-dcm-rcd-clamp` | active | `flyback_losses` | L_lk = 1 µH, RCD clamp 60 V: P_cl = 0.100671 W, D = 0.231272 |
| `topology/flyback-ccm-clamp-reset` | active | `flyback_losses` | CCM, L_lk = 1 µH, V_cl = 60 V, 4 A: exact reset and commutation, D = 0.338672, P_cl = 1.231045 W (v2.11.0) |
| `topology/push-pull-diode` | active | `push_pull_losses` | V_out = 2DV_in/n, freewheeling split in the centre-tapped rectifier |
| `topology/push-pull-sync` | active | `push_pull_losses` | synchronous rectifier, negative drain → source current |
| `topology/bidirectional-cll-fha` | active | `bidirectional_cll_losses` | FHA of the Hillers/Christen/Biela 2012 tank, 450 V → 30 V, 150 kHz: 2272.3 W (V23-AI-03) |
| `topology/bidirectional-cll-time-domain` | active | `periodic_steady_state` | exact ideal CLL at the same point: 1421.5 W, ZVS at −5.72 A (`k_snubber` 1e-8, `secondary_leakage_rel` 1e-6, V23-AI-03) |
| `topology/bidirectional-cll-time-domain-po` | active | `periodic_steady_state` | exact CLL at 450 V → 48 V, 127 kHz (PO mode, no FHA solution): 1683.0 W (`k_snubber` 1e-8, `secondary_leakage_rel` 1e-6) |
| `topology/cllc-fha` | active | `cllc_losses` | CLLC template tank, FHA: 2986.4 W (V23-AI-03) |
| `topology/cllc-fha-n2` | active | `cllc_losses` | n = 2, secondary tank on the secondary side: same referred circuit, same power |
| `topology/cllc-time-domain` | active | `periodic_steady_state` | exact ideal CLLC: 1721.5 W (`k_snubber` 1e-8) |
| `topology/push-pull-leakage` | active | `push_pull_losses` | turn-on energy with 100 nH leakage: loop 0.75·L_lk, factor 0.307194 at 6 A, 24 V; clamp loss |
| `topology/boost-switching-temperature` | active | `boost_losses` | switching energies at 125 °C with `e_on_tc`, `e_off_tc` |
| `topology/buck-shared-heatsink-switching-tc` | active | `buck_thermal` | the same in the thermal feedback: linear system in T_j |
| `topology/flyback-ccm-recovery-c-oss` | active | `flyback_losses` | turn-on energy that the leakage leaves, recovery of the rectifier, energy of C_oss |
| `topology/full-bridge-psfb-recovery` | active | `full_bridge_losses` | recovery of the rectifier diodes at the commutated inductor current |
| `topology/full-bridge-psfb-recovery-time-domain` | active | `periodic_steady_state` (template `full_bridge`) | the same in the simulated steady state |
| `topology/cllc-exact` | active | `cllc_losses` | exact steady state with R_DS(on) in the tank, below resonance, hard turn-on |
| `topology/bidirectional-cll-exact` | active | `bidirectional_cll_losses` | the same for the CLL at 450 V → 48 V, where the FHA has no solution |
| `topology/bidirectional-cll-exact-reverse` | active | `bidirectional_cll_losses` | 40 V → 450 V, power back |
| `thermal/coupled-closed-form` | active | `buck_losses` (low side) | linear-TC fixed point, loop gain 0.40 |
| `thermal/foster-step` | active | `thermal_impedance` | Z_th(t) of a Foster network, limits |
| `thermal/rc-step` | active | `thermal_step_response` | single RC step response |
| `thermal/foster-cauer` | active | `foster_to_cauer` | exact Cauer elements, R_th and Z_th(t) preserved |
| `thermal/shared-heatsink` | active | `shared_heatsink_temperatures` | 2 devices on one sink, fixed losses |
| `thermal/shared-heatsink-coupled` | active | `shared_heatsink_temperatures` | multi-device electro-thermal fixed point |
| `thermal/shared-heatsink-runaway` | active | `shared_heatsink_temperatures` | coupled runaway (ρ = 1.34) → error (`expect_error`) |
| `thermal/drawn-heatsink-two-chips` | active | `circuit_losses` | thermal network drawn in the schematic: two chips that heat each other, losses linear in T_j, 3-node linear solve (jouleon/jouleon#422) |
| `thermal/junction-over-time-two-chips` | active | `circuit_losses` | the same from ambient: T_j after 0.2 s by matrix exponential, feedback every 1 ms (jouleon/jouleon#421) |
| `thermal/heatsink-warm-up` | active | `circuit_losses` | thermal network without circuit and semiconductor: two heat capacities, one heat source, eigenvalues of the 2×2 system |
| `thermal/resistor-heat` | active | `circuit_losses` | resistor with a temperature coefficient that heats a drawn thermal network: root of a quadratic equation |
| `transient/rc-step` | active | `transient_simulate` | RC charging v_c(t), i_r(t), rel 1e-4 at dt = τ/100 |
| `transient/rl-step` | active | `transient_simulate` | RL build-up i_l(t), v_l(t), rel 1e-4 at dt = τ/100 |
| `transient/rlc-ringdown` | active | `transient_simulate` | series RLC ω_d and α (ringdown measure), rel 1e-3 |
| `transient/buck-ideal-ss` | active | `periodic_steady_state` | ideal buck PSS: V_out, I_L, ΔI_L, ΔV with written error estimates |
| `transient/half-bridge-ss` | active | `periodic_steady_state` | half bridge, R-L load to the midpoint: switch avg/RMS = triangle forms |
| `transient/energy-balance` | active | `periodic_steady_state` | buck with R_on, R_L, ESR: P_in − P_out − Σ losses ≤ 1e-6·P_in |
| `transient/buck-mode1-vs-mode3` | active | `periodic_steady_state` | example-si-100v buck: mode-3 losses and T_j = `buck_losses` |
| `transient/opamp-integrator` | active | `transient_simulate` | ideal operational amplifier (nullor): integrator ramp −V·t/(R·C), rel 1e-9 |
| `transient/opamp-difference-amplifier` | active | `transient_simulate` | ideal difference amplifier: 10·(v2 − v1) matched, common-mode gain 9.009e-3 with 1 % mismatch, rel 1e-9 |
| `transient/opamp-single-pole-step` | active | `transient_simulate` | operational amplifier with A_OL, GBW, r_out: closed-loop gain and bandwidth from the step response, rel 1e-4 (settled value 1e-7) |
| `transient/capacitive-divider-sine` | active | `transient_simulate` | loop of a source and capacitors only (#303): sine on a capacitive divider, amplitude 86.45 V, source current, rel 2e-7 |
| `transient/capacitive-divider-pulse` | active | `transient_simulate` | charge redistribution in a capacitor loop (#303): pulse on a capacitive divider, jumps ±ΔV·C1/(C1 + C2) at the start and at every edge, rel 1e-6 |
| `transient/opamp-charge-amplifier` | active | `transient_simulate` | charge amplifier with an ideal amplifier (capacitor loop through the virtual short, #303): −(C_s/C_f)·jωτ/(1 + jωτ), 1.548 V, rel 2e-7 |
| `transient/thyristor-half-wave-rl` | active | `transient_simulate` | thyristor with firing angle 60° on R-L: current to its end at β, hold-off time (2π − β)/ω (jouleon/jouleon#426) |
| `control/buck-frequency-response` | active | `circuit_frequency_response` | switched buck, duty cycle to v_out = V_in·Z/(r + jωL + Z), no delay, 100 Hz to 80 kHz (jouleon/jouleon#427) |
| `transient/buck-mode3-inductor-ccm` | active | `periodic_steady_state` | mode-3 inductor core + winding loss from the simulated current = analytic triangle model within 1 % (CCM, BETA-CORE-01) |
| `transformer/step-resistive-load` | active | `schematic_simulate` | DC step on winding 1, 2.5 Ω on winding 2: eigen solution of L·di/dt = u − R·i, τ = 0.39 µs and 1.03 ms, rel 1e-3 (V23-VER-02) |
| `transformer/sine-steady-state` | active | `schematic_simulate` | 50 kHz sine, phasor steady state from the winding `i0`, abs 1e-3 of the peak |
| `transformer/centre-tap-sine` | active | `schematic_simulate` | three windings, grounded centre tap, one load per half: dot convention, ampere-turn balance |
| `field2d/laplace-manufactured` | active | `field2d_convergence` | P1 Laplace, manufactured solution: L2 order 2, H1 order 1 |
| `field2d/bar-rdc` | active | `field2d_current_flow` | F1 straight bar R = l/(σ·w·t) (P1-exact) |
| `field2d/coax-c` | active | `field2d_capacitance` | F4 coax C' = 2πε/ln(b/a) |
| `field2d/plate-c` | active | `field2d_capacitance` | F4 parallel plate, Neumann sides, C' = εw/d (P1-exact) |
| `field2d/plate-c-two-layer` | active | `field2d_capacitance` | F4 two dielectric layers in series (interface condition) |
| `field2d/microstrip-c-narrow` | active | `field2d_capacitance` | F4 microstrip w/h = 0.2 vs. Hammerstad–Jensen (MoM cross-check) |
| `field2d/microstrip-c` | active | `field2d_capacitance` | F4 microstrip w/h = 1.9 (≈ 50 Ω) vs. Hammerstad–Jensen |
| `field2d/microstrip-c-wide` | active | `field2d_capacitance` | F4 microstrip w/h = 8 vs. Hammerstad–Jensen |
| `field2d/two-conductor-cmatrix` | active | `field2d_capacitance` | F4 Maxwell C matrix of rod, shell and ground (closed form) |
| `field2d/coax-l` | active | `field2d_extract_rl` | F2 coax L' with thick outer conductor, DC R' |
| `field2d/toroid-l` | active | `field2d_extract_rl` | F2 planar top view toroid L = μN²h/(2π)·ln(r2/r1) + winding layers |
| `field2d/coaxial-coils-m` | active | `field2d_extract_rl` | F2 axisymmetric mutual inductance, Maxwell filament formula averaged |
| `field2d/round-wire-skin` | active | `field2d_extract_rl` | F3 round wire Z'(ω), Bessel solution, a/δ up to 9.6 |
| `field2d/slot-conductor` | active | `field2d_extract_rl` | F3 conductor in ideal slot, Field's R and L factors, ξ up to 9.6 |
| `field2d/dc-limit` | active | `field2d_extract_rl` | f = 0 (static) and F3 at 1 Hz give the same tube R', L' |
| `field2d/proximity-two-wires` | active | `field2d_extract_rl` | F3 two-wire loop R', exact multipole/Bessel series |
| `field2d/mesh-convergence-coax-c` | active | `field2d_convergence` | order 2 and Richardson value of coax C' |
| `field2d/mesh-convergence-coax-l` | active | `field2d_convergence` | order 2 and Richardson value of coax L' |
| `field2d/mesh-convergence-round-wire` | active | `field2d_convergence` | order 2 and Richardson value of R_ac at 100 kHz |
| `field2d/round-wire-copper-loss` | active | `field2d_rac_sweep` | F3 R_ac(f) at 12 harmonics → harmonic copper loss of a buck triangle current, rel 1 % (slow) |
| `field2d/busbar-ac` | active | `field2d_extract_rl` | F3 busbar 10 × 2 mm R'(f), L'(f) up to t/δ = 9.6 vs. an independent volume integral equation (Richardson, ≤ 1e-5), DC Grover GMD |
| `field2d/microstrip-field-gauss` | active | `field2d_field_map` | microstrip field map: ∮D·n = C'·V within 1 % of the same solve, 2 % of the MoM C' (BETA-FEM-01) |
| `field2d/f6-cylinder-uniform-q` | active | `field2d_thermal` | F6 custom cylinder, uniform q, fixed surface T: T(0) = T_s + q·R²/(4λ), mean, Q'; 0.5 % of the rise (V12-VER-01) |
| `field2d/f6-wire-insulation-convection` | active | `field2d_thermal` | F6 insulated wire with convection: series thermal resistances, T(0), T(r1), T(r2), region means, Q' |
| `field2d/f6-slab` | active | `field2d_thermal` | F6 on a Gmsh 2.2 structured mesh (template msh): parabolic slab profile, P1-exact at the nodes (1e-9), face heat flows |
| `field2d/f6-sigma-t-fixed-point` | active | `field2d_thermal` | DC σ(T) fixed point of an insulated wire: T̄ = T_amb + P'(T̄)·R'_th (linear closed form, loop gain 0.165) |
| `field2d/f5-rl-step-stranded` | active | `field2d_transient` | F5 stranded coax loop in the MNA circuit, 5 V step: i(t), τ_63 = N²l_zL'/R_tot within 1 % (slow) |
| `field2d/f5-round-wire-sine-vs-bessel` | active | `field2d_transient` | F5 round wire, sine at a/δ = 2: ωL' vs. Bessel Z'(ω) 2 %; R', P̄ vs. Bessel at the BE frequency s_h 1 % (slow) |
| `field2d/f5-round-wire-sine-vs-bessel-x5` | active | `field2d_transient` | same at a/δ = 5 (slow) |
| `field2d/custom-axisym-loop-l` | active | `field2d_extract_rl` | axisymmetric custom F2: one-turn loop R = 20 mm, a = 2 mm vs. Rosa/Grover 66.298 nH, 1 % (slow, V20-VER-01) |
| `field2d/f6-axisym-hollow-cylinder` | active | `field2d_thermal` | axisymmetric F6 hollow cylinder: log profile, mean, Q = 2πλHΔT/ln(r_o/r_i), 1e-3 (heat_w positive = leaving the domain) |
| `field2d/f6-transient-slab-first-mode` | active | `field2d_thermal` (custom, `transient`) | transient F6 slab, CN: max and mean at τ1, 2τ1 vs. Fourier series, 1 % |
| `field2d/f2-saturated-gapped-ring` | active | `field2d_extract_rl` (custom, `bh_currents`) | non-linear F2 gapped ring, atan B-H law: λ, L_app, L_diff vs. 1D radial-filament circuit, 2 % (slow) |
| `field2d/axisym-solenoid-core-l` | active | `field2d_extract_rl` (custom axisymmetric) | ψ = r·A_φ F2: long solenoid on a μ_r 1000 core vs. the closed form, 0.1 % (v2.9.0) |
| `field2d/axisym-solenoid-saturation` | active | `field2d_extract_rl` (custom axisymmetric, `bh_currents`) | non-linear axisymmetric F2: Ψ, L_app at three table points vs. the 1D magnetic circuit, 0.1 % (v2.9.0) |
| `field2d/axisym-f5-rl-step` | active | `field2d_transient` (custom axisymmetric) | axisymmetric F5 in the MNA circuit: RL step i(t) vs. closed form, 0.5 % (v2.9.0) |
| `field2d/custom-round-wire-rdc` | active | `field2d_extract_rl` (custom) | free-geometry round wire = template outline: R' vs. the exact polygon area 1e-6, L' 1 % (v2.9.0) |
| `field2d/custom-coax-l` | active | `field2d_extract_rl` | free geometry model (template custom) of a coax: L', R'_dc vs. closed form 0.5 % |
| `field2d/custom-coax-c` | active | `field2d_capacitance` | free geometry model of a coax: C' = 2πε/ln(b/a) 0.5 % |
| `field2d/feldlabor-round-wire-skin` | active | `field2d_extract_rl` | NILM Feldlabor: 6 mm copper wire at 50 Hz … 1 kHz, Bessel solution 1 % |
| `field2d/feldlabor-wire-band-c` | active | `field2d_capacitance` (custom) | NILM Feldlabor: conductor d = 6 mm, PVC, copper band 2 mm above: C' = 2πε/ln(b/a) 0.5 % |
| `field2d/feldlabor-capsense-stack-c` | active | `field2d_capacitance` (custom) | NILM Feldlabor: capacitive sensor plates under the conductor, Maxwell matrix of series layers; C_p1 = 0 (shielded), ΔC = C_p2, 1e-8 |
| `field2d/probe-round-wire-b` | active | `field2d_extract_rl` (`points`) | field probe: B of a 6 mm round wire per ampere at points in the air (Ampère, 0.75 %) and inside (uniform J at DC, 1 %; Bessel at 1 kHz, 2 % of the surface field) |
| `field2d/probe-coax-e` | active | `field2d_capacitance` (`points`) | field probe: φ and E in a coaxial capacitor at 12 V, E = V/(r·ln(b/a)) 2 %, φ 0.5 % of V |
| `field2d/probe-custom-two-wire-b` | active | `field2d_extract_rl` (custom, `points`) | field probe: B of a go and return wire at four sensor positions inside a circular flux wall, line currents and images, 0 and 50 Hz, 0.75 % |
| `losses/steinmetz-ige-sine` | active | `magnetics_losses` | iGSE with sine B = Steinmetz k·f^α·B̂^β, k_i |
| `losses/igse-triangle` | active | `magnetics_losses` | piecewise-linear iGSE, triangle B, D = 0.25 |
| `losses/dowell-foil` | active | `magnetics_losses` | Dowell F_R(f), 4 foil layers, Δ = 1e-3 … 3 |
| `losses/copper-tc` | active | `magnetics_losses` | R(T) with IEC 60028 copper, 120 °C |
| `losses/dowell-foil-hot` | active | `magnetics_losses` | Dowell F_R at 100 °C with ρ(T) in δ (F_R(100 kHz) = 1.836, not 2.424) |
| `losses/dowell-delta1-m1` … `-m5` | active | `magnetics_losses` | Dowell F_R at Δ = 1 (complex form, oracle) and the low-Δ limit at Δ = 0.05, m = 1 … 5 (V20-VER-01) |
| `losses/steinmetz-fit-range-inside` | active | `magnetics_losses` | Steinmetz value inside the fit range, no warning (`expect_warnings: []`) |
| `losses/steinmetz-fit-range-b-outside` | active | `magnetics_losses` | B̂ above the fit range: value plus a fit-range warning |
| `losses/steinmetz-fit-range-f-outside` | active | `magnetics_losses` | f above the fit range: value plus a fit-range warning |
| `losses/winding-harmonic-triangle` | active | `magnetics_losses` | harmonic copper loss of a buck triangle, F_R ∝ √f above a corner, Hurwitz-zeta series |
| `magnetics/fit-range-triangle-symmetric` | active | `magnetics_losses` | triangle D = 0.5: both ramp f_eq = f = 100 kHz, inside the fit range, no warning; P_v by iGSE closed form |
| `magnetics/fit-range-triangle-asymmetric` | active | `magnetics_losses` | triangle D = 0.2 at 250 kHz: rise f/(2D) = 625 kHz above f_max (one warning), fall 156.25 kHz inside |
| `magnetics/dc-bias-buck-above` | active | `evaluate_project` | buck 20 A, L = 11.25 µH, N·A_e = 5e-4 m²: B_dc = 0.45 T > ΔB/2 = 0.045 T → DC-bias warning, `warning_details` b_dc_t 0.45 T, delta_b_t 0.09 T; P_core unchanged (V1-CORE-01, #170) |
| `magnetics/dc-bias-buck-at-threshold` | active | `evaluate_project` | same at I_out = ΔI/2 = 2 A: B_dc = ΔB/2 (strict threshold, CCM boundary) → no warning at all |
| `magnetics/saturation-ferrite-above` | active | `magnetics_losses` | example-ferrite, sine 100 kHz, B̂ 0.2 T, b_dc 0.2 T at 100 °C: b_max 0.4 T > B_sat 0.39 T → saturation warning, `warning_details` b_max_t, b_sat_t (#170) |
| `magnetics/saturation-ferrite-below` | active | `magnetics_losses` | same with b_dc 0.18 T: b_max 0.38 T < 0.39 T → no warning |
| `magnetics/saturation-ferrite-interpolated` | active | `magnetics_losses` | 62.5 °C: B_sat = 0.49 − 0.10·37.5/75 = 0.44 T from the table, b_dc 0.25 T → b_max 0.45 T > 0.44 T (#170) |
| `magnetics/design-ee-gapped-fringing` | active | `magnetics_design` | designer on buck-inductor-design.jouleon: McLyman F, L, B̂, iGSE, Dowell layout and loss, McLyman T fixed point, B_sat margin |
| `magnetics/design-ee-gapped-no-fringing` | active | `magnetics_design` | same with F = 1 |
| `magnetics/design-toroid-ungapped` | active | `magnetics_design` | ungapped toroid L = μ0μ_rN²A_e/l_e with IEC 60205 constants |
| `magnetics/design-buck-proposal` | active | `magnetics_design` (action propose) | turns / gap proposal by hand: smallest N = 10 = lowest loss, 21 candidates |
| `mission/rc-step` | active | `simulate_mission` | Foster RC step, exact update, rel 1e-9 |
| `mission/rc-step-trapezoidal` | active | `simulate_mission` | Cauer stage, trapezoidal at τ/100, 1e-3 of the rise |
| `mission/periodic-square` | active | `simulate_mission` | periodic steady-state max/min closed form, converged rainflow cycle |
| `mission/energy-balance` | active | `simulate_mission` | two-stage Cauer, node temperatures by expm, ∫P = stored + to ambient |
| `mission/rainflow-astm-e1049` | active | `rainflow` | ASTM E1049-85 Fig. 6 example |
| `measurement/sinc3-tone` | active | `measurement_chain` | sinc³ samples of a tone: gain sinc(fT)³, delay 1.5·T, zeros at k·f_data, LSB/√12 |
| `measurement/current-sensor-ripple-alias` | active | `measurement_chain` | current sensor + sinc³: gain at 50 Hz and 20.1 kHz, alias 5.5 kHz, LSB in A, noise integral, DC estimate |
| `control/buck-pid` | active | `controller_design` | duty cycle, crossover, phase and gain margin, maximum sensitivity, deviation and recovery after a load step, PID |
| `control/buck-pi-light-load` | active | `controller_design` | the same for a PI controller limited by the filter resonance |
| `control/boost-pid` | active | `controller_design` | the same for a boost with its right half-plane zero |
| `emc/lc-filter-response` | active | `emc_filter_response` | insertion loss of both modes and output impedance of a filter with 2 × 10 µH, 1 µF and 2 × 4.7 nF from the closed form of its two L-C half sections: with Z = 50 Ω on both sides, C on the converter side and L on the network side, IL = \|1 + Z·Y\|·\|Z + jωL\|/(2Z) with Y = jωC + 1/(Z + jωL); differential mode L = 2·10 µH, C = C_X + C_Y/2; common mode L = 10 µH/2, C = 2·C_Y; Z_out = ωL/\|1 − ω²LC\| |
| `emc/mains-rectifier` | active | `signal_analysis` | power, power factor, THD and harmonics of the mains current of a bridge rectifier with capacitor, class D limits of IEC 61000-3-2, against an own Runge-Kutta integration |
| `emc/radiated-cable` | active | `radiated_emission` | field strength of cables with common-mode current and of a small loop at 1 m, 3 m and 10 m and margins to UN R10 and CISPR 11 class A, against an own calculation with the potentials of current and charge |
| `emc/half-bridge-5uh` | active | `conducted_emission` | levels of both lines, common and differential mode of a half bridge at 5 µH networks, margin to class A, against ngspice |
| `switching/hemt-double-pulse` | active | `double_pulse_test` | E_on, E_off, heat, dv/dt and peaks of a GaN-like HEMT half bridge against ngspice |
| `optimize/buck-f-sw-isothermal` | active | `optimize_design` | f* = (R·k²·I_ref·V_ref/(6(E_on+E_off)·I·V_in))^(1/3) = 21.086 kHz |
| `library/propose-component-units` | active | `propose_component` | SI prefixes → SI (mΩ, nC, µJ/uJ, kV, °C/W), pages kept, key order |
| `library/propose-component-energy-prefix` | active | `propose_component` | 25 µJ read as 25 J: E/(V·I) = 4.17 ms outside 1 ns … 10 µs → error (`expect_error`) |
| `library/propose-component-implausible` | active | `propose_component` | 45 Ω for R_DS(on) (lost "m") outside 10 µΩ … 20 Ω → error (`expect_error`) |
| `examples/buck-inductor` | active | `evaluate_project` | example project: buck + ferrite inductor, devices and inductor losses, efficiency, DC-bias warning |
| `examples/half-bridge` | active | `evaluate_project` | example project: SiC half bridge |
| `examples/b6-heatsink` | active | `evaluate_project` | example project: B6 with T_j-dependent IGBTs on one heat sink |
| `examples/user-component` | active | `evaluate_project` | format 7 project with an embedded copy of example-si-100v = built-in part, total 9.38530 W (V1-IO-01; the tool reads `ProjectDocument`) |
| `examples/buck-drive-cycle` | active | `evaluate_project` | format 8, base point, shared heat sink with R_DS(on)(T_j) |
| `examples/buck-optimizer` | active | `evaluate_project` | format 8, f_sw = 50 kHz, L = 10 µH → ΔI = 18 A |
| `examples/buck-inductor-design` | active | `evaluate_project` | format 8, base point and stored inductor loss balance |
| `examples/buck-drive-cycle-mission` | active | `load_profile_simulate` | mode 4 of the drive cycle vs. quasi-static junction + sink ODE |

The transient cases and the proposed tools `transient_simulate` and `periodic_steady_state` are
described in [`transient/README.md`](transient/README.md).
The V2.3 topology cases and their proposed tools are described in
[`topology/README.md`](topology/README.md), the transformer cases in
[`transformer/README.md`](transformer/README.md).
The 2D field cases, their proposed tools and shared conventions are described in
[`field2d/README.md`](field2d/README.md).
The magnetics loss cases and the proposed tools `magnetics_losses` and `field2d_rac_sweep` are
described in [`losses/README.md`](losses/README.md).

Tool names and fields of a `pending` case are proposals written before its tool exists. The PR
that adds a tool may rename fields (and then updates `input` and the JSON pointers of the case),
but never the physical inputs or the expected values; it switches the status to `active`.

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

## Expected warnings (`expect_warnings`)

`"expect_warnings": ["fit range"]` lists substrings that must each occur in some entry of the
result's `/warnings` (list of strings); `[]` requires `/warnings` to be empty or absent. The
numeric `expected` values are checked as usual. Used by `losses/steinmetz-fit-range-*`,
`magnetics/*` and `examples/buck-inductor`;
implemented in `jouleon_ai::reference` (BETA-AI-01).

The numbers of a loss-model warning are checked through the structured list
`/warning_details` that every tool returning such warnings carries next to `/warnings` (#170,
v2.12.0): one object per loss-model warning, same order, e.g.
`{"path": "/warning_details/0/b_sat_t", "value": 0.39, "rel_tol": 1e-12}`. Used by
`magnetics/saturation-ferrite-*` and `magnetics/dc-bias-buck-above`.
