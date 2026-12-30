# Topology reference cases

Each case folder holds `case.json` (tool input and expected values) and `README.md` (derivation,
hand numbers, tolerance). The older cases (buck, half bridge, B6) are active; this page describes
the **V2.3 cases** (V23-VER-02, issue #239), written from the literature before the topology
models existed (V23-CORE-02 … V23-CORE-06). All cases are `active` (tools `boost_losses`,
`dab_losses`, `full_bridge_losses`, `flyback_losses`, `push_pull_losses` of V23-AI-01 and
`cllc_losses`, `bidirectional_cll_losses` and the `cllc` / `bidirectional_cll` templates of
`periodic_steady_state` of V23-AI-03; `status` in `case.json`); `full-bridge-psfb-duty-loss`
since the PSFB model solves its interval equations exactly (V23-CORE-08). The physics review
is V23-VER-02 part 2.

## V2.3 cases

| Id | Status | Tool | Checks |
|----|--------|------|--------|
| `boost-ccm-sync` | active | `boost_losses` | M = 1/(1 − D), triangle RMS, signed switching currents of the synchronous boost |
| `boost-forced-ccm-zvs` | active | `boost_losses` | negative valley current: low side turns on at −1 A (ZVS), high side turns off hard |
| `boost-dcm-diode-verifier` | active | `boost_losses` (`l` instead of `i_ripple`) | DCM boost: K < K_crit, D = √(K·M(M − 1)), zero-current turn-on and diode turn-off |
| `dab-sps-matched` | active | `dab_losses` | P = n·V₁·V₂·φ(π − φ)/(2π²·f·L), matched voltages: ZVS on both bridges |
| `dab-sps-light-load-zvs-loss` | active | `dab_losses` | voltage mismatch at small φ: the secondary bridge loses ZVS (i_on = +5.56 A) |
| `dab-sps-reverse-power` | active | `dab_losses` | φ < 0: power flows back (P = −7500 W), signs of all averages flip |
| `dab-sps-zvs-boundary` | active | `dab_losses` | φ = (π/2)(1 − d) = π/8 exactly: the secondary commutates 0 A, switching loss 0 for any E ∝ I model |
| `full-bridge-psfb-no-leakage` | active | `full_bridge_losses` | PSFB with L_lk = 0: D = n·V_out/V_in, circulating current, leading/lagging switch currents |
| `full-bridge-psfb-duty-loss` | active | `full_bridge_losses` | PSFB with L_lk = 5 µH: exact duty loss, lagging-leg ZVS energy |
| `full-bridge-psfb-duty-loss-zero-ripple` | active | `full_bridge_losses` | ΔI = 0: ΔD = 4·f·L_lk·I_out/(n·V_in) exact, commutation ramp in the RMS values, rectifier overlap, I_in = P/V_in (own `oracle.py`) |
| `flyback-ccm` | active | `flyback_losses` | M = D/(n(1 − D)), magnetizing ripple, switch and rectifier currents |
| `flyback-dcm` | active | `flyback_losses` | DCM: M = D/√K, triangular currents |
| `flyback-dcm-rcd-clamp` | active | `flyback_losses` | leakage energy and part of the magnetizing energy go to the RCD clamp |
| `flyback-ccm-clamp-reset` | active | `flyback_losses` | CCM exact for the ideal circuit: leakage reset and turn-on commutation in the charge balance, P_in = P_out + P_clamp (v2.11.0) |
| `push-pull-diode` | active | `push_pull_losses` | V_out = 2D·V_in/n, freewheeling current split in the centre-tapped rectifier |
| `push-pull-sync` | active | `push_pull_losses` | synchronous rectifier (negative drain → source current), low duty |
| `bidirectional-cll-fha` | pending | `bidirectional_cll_losses` | LLC/CLL FHA gain with the tank of Hillers/Christen/Biela 2012 |
| `bidirectional-cll-time-domain` | pending | `periodic_steady_state` (template `bidirectional_cll`) | exact ideal circuit at the FHA point: 1421.5 W instead of 2272.3 W |
| `bidirectional-cll-time-domain-po` | pending | `periodic_steady_state` (template `bidirectional_cll`) | nominal 450 V → 48 V, 127 kHz, PO mode; FHA has no solution |
| `cllc-fha` | pending | `cllc_losses` | CLLC FHA (template tank) |
| `cllc-fha-n2` | pending | `cllc_losses` | n = 2, secondary tank on the secondary side: same referred circuit, same power |
| `cllc-time-domain` | pending | `periodic_steady_state` (template `cllc`) | exact ideal CLLC: 1721.5 W instead of 2986.4 W |
| `push-pull-leakage` | active | `push_pull_losses` | turn-on energy with 100 nH leakage: loop 0.75·L_lk, factor 0.307194 at 6 A, 24 V; clamp loss |
| `boost-switching-temperature` | active | `boost_losses` | switching energies at 125 °C with `e_on_tc`, `e_off_tc` |
| `buck-shared-heatsink-switching-tc` | active | `buck_thermal` | the same in the thermal feedback: linear system in T_j |
| `flyback-ccm-recovery-c-oss` | active | `flyback_losses` | turn-on energy that the leakage leaves, recovery of the rectifier, energy of C_oss |
| `full-bridge-psfb-recovery` | active | `full_bridge_losses` | recovery of the rectifier diodes at the commutated inductor current |
| `full-bridge-psfb-recovery-time-domain` | active | `periodic_steady_state` (template `full_bridge`) | the same in the simulated steady state |
| `boost-schottky-turn-on` | active | `boost_losses` | second turn-on energy for a diode without recovery, own temperature coefficient |
| `boost-schottky-turn-on-missing` | active | `boost_losses` | only the body-diode energy known: it counts, and a warning says "too high" |
| `boost-schottky-turn-on-time-domain` | active | `periodic_steady_state` (template `boost`) | the same as the first in the simulated steady state |
| `buck-gan-turn-on` | active | `buck_thermal` | GaN HEMTs that conduct in reverse without recovery |
| `cllc-exact` | active | `cllc_losses` | exact steady state with R_DS(on) in the tank, below resonance, hard turn-on |
| `bidirectional-cll-exact` | active | `bidirectional_cll_losses` | the same for the CLL at 450 V → 48 V, where the FHA has no solution |
| `bidirectional-cll-exact-reverse` | active | `bidirectional_cll_losses` | 40 V → 450 V, power back |

Oracles: `tests/oracle/v32_resonant_resistive.py` (the `-exact` cases), `tests/oracle/v32_push_pull_leakage.py`,
`tests/oracle/v40_commutation_losses.py` (temperature, turn-on, recovery and capacitive losses),
`tests/oracle/v50_freewheel_turn_on.py` (turn-on energy that fits the freewheeling device),
`tests/oracle/v23_{boost,dab,full_bridge,flyback,push_pull,resonant}.py`
(helpers `v23_common.py`, `v23_resonant_lib.py`) and
`full-bridge-psfb-duty-loss-zero-ripple/oracle.py`. Each recomputes every expected value of its
cases by a second route (simulated waveform, numerical integration, shooting on the exact
circuit) and compares with `case.json`; none imports Jouleon.

## Tool interface (V23-AI-01, V23-AI-03)

Tool names, input field names and result paths are those of the tools in
`crates/jouleon-ai/src/tools/topology.rs` (the tool names and input schemas are a contract: only
additive changes). The cases use them as written below.

**Input.** The operating-point fields are those of the stubs in
`crates/jouleon-core/src/topology/<x>.rs` (format v11 contract, V23-INT-01), all SI:
`v_in`, `v_out`, `i_out`, `i_ripple`, `f_sw`, `n` (= N_p/N_s), `l_s`, `phase_shift`, `l_lk`,
`l_m`, `v_clamp`, `c_s`, `l_p`, `l_r1`, `c_r1`, `l_r2`, `c_r2`. Devices are given inline per
role, so that the cases do not depend on library data:

- MOSFET `<role>_device`: `{ r_ds_on_25 (Ω), r_ds_on_tc (1/K), e_on_ref (J), e_off_ref (J),
  i_ref (A), v_ref (V) }`; every case sets `r_ds_on_tc = 0`, so `t_j` (°C) does not matter and the
  conduction losses are I_rms²·R_DS(on) exactly.
- Diode `<role>_diode`: `{ v_f0 (V), r_f (Ω) }`, conduction loss V_F0·I_avg + r_F·I_rms².

The values are generic example values (not datasheet values). Switching losses are not checked
(they depend on the model's energy scaling, while the switching-instant currents below do not),
except in `dab-sps-zvs-boundary`, where the commutated current is 0 and every energy model with
E → 0 for I → 0 gives 0 W.

**Result.** Per switch position `<side>/<position>` (e.g. `primary/a_upper`, `low_side`,
`switches/a`, `rectifier/a_upper`): `i_avg_a`, `i_rms_a`, `i_on_a`, `i_off_a`, `v_block_v`,
`conduction_w`; plus topology quantities (`duty`, `power_w` or `p_out_w`, `i_in_avg_a`, inductor
and transformer currents). Each case README lists its paths.

**Resonant converters** (`cllc_losses`, `bidirectional_cll_losses`, and `periodic_steady_state`
with `"template": "cllc"` / `"bidirectional_cll"`): both tools and the templates return the same
paths: `f_r_hz` (primary series resonance), `p_out_w` (into `v_out`, signed), `i_out_a`,
`i_in_avg_a`, `primary_tank_rms_a` / `secondary_tank_rms_a` (CLLC) or `tank_rms_a` /
`transformer_secondary_rms_a` (CLL), `magnetizing_rms_a` and the positions `primary/*`,
`secondary/*` (`i_rms_a`, `i_on_a`, `i_off_a`, `v_block_v`, `conduction_w`, `switching_w`).
Optional input `direction` (`forward` default, `reverse`). The two loss tools take `method`: `exact` (default,
steady state of the switched circuit with the on-resistances) or `fha` (first-harmonic approximation, the
`-fha` cases). The time-domain cases pass
`k_snubber` (and, for the CLL, `secondary_leakage_rel`): numerical parameters of the circuit
templates that the case READMEs explain.

## Conventions

- **Turns ratio** n = N_p/N_s everywhere (stub contract). Erickson & Maksimović write the
  transformer as 1:n_E with n_E = N_s/N_p, so their M = n_E·D (push-pull: 2·n_E·D) reads
  M = D/n (2D/n) here. The wave-0 transformer element uses n_k = N_k/N_1 per winding
  (`circuit::transformer`), i.e. n_2 = 1/n for a two-winding transformer.
- **Referral.** Leakage, series and magnetizing inductances are referred to the primary
  (L_s, L_lk, L_m, L_p), except the CLLC secondary tank, which the stub gives on the secondary
  side (L_r2, C_r2; referred n²·L_r2, C_r2/n²).
- **Switch currents** are signed: MOSFETs drain → source, diodes anode → cathode. A synchronous
  rectifier therefore carries a negative drain → source current. `i_on_a` / `i_off_a` are the
  currents at the turn-on / turn-off instant.
- **ZVS yes/no** is encoded as the sign of `i_on_a` (the runner compares numbers only): a
  MOSFET turns on at zero voltage when its current at turn-on is ≤ 0 (the body diode or channel
  already carries reverse current and the dead time is ideal), and hard when it is > 0. A
  separate boolean result (e.g. `zvs`) would need runner support for non-numeric expected
  values (request in the V23-VER-02 report).
- **DAB phase shift** φ > 0: the secondary bridge lags, power flows primary → secondary (stub).
- **Ideal model** in every closed form: no dead time, no output capacitance, constant DC
  voltages, ideal transformer apart from the named leakage / magnetizing inductances. Device
  resistances enter only the conduction losses (they do not change the waveforms).

## Tolerances

Closed-form cases use `rel_tol` 1e-9 (arithmetic): a mode-1 model that implements the same
ideal waveforms reproduces them to rounding; anything else is a model difference that the
report has to explain (the README of each case states which simplifications a model may not
make). Cases whose expected value comes from a root finder use 1e-6 (`full-bridge-psfb-duty-loss`,
`cllc-fha`, `cllc-fha-n2`), so that a model's own root finder may stop earlier than the oracle's.
The mode-3 time-domain cases use 1e-3 or 5e-3 with a sensitivity argument in their README.
