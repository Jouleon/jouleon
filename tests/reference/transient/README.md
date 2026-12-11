# Transient circuit cases (phase 4)

Reference cases for the circuit simulator (simulation mode 3), written test first: all are
`pending` until the tools exist (P4-AI-01, issue #123). The tool names and input schemas below are
**proposals** and the contract for that task. It may rename fields (and then updates `input` and
the JSON pointers of the cases), but never the physical inputs, the expected values or the
tolerances without a written reason.

All values in SI units (V, A, Ω, H, F, s, Hz, W), temperatures in °C. Oracles: `oracle.py` per
case, shared models in [`transient_oracle.py`](transient_oracle.py) (NumPy/SciPy, no Jouleon).

| Id | Tool | Checks | Tolerance |
|----|------|--------|-----------|
| `transient/rc-step` | `transient_simulate` | v_c(t), i_r(t) of RC charging vs. closed form | rel 1e-4 at dt_max = τ/100 |
| `transient/rl-step` | `transient_simulate` | i_l(t), v_l(t) of RL build-up vs. closed form | rel 1e-4 at dt_max = τ/100 |
| `transient/rlc-ringdown` | `transient_simulate` | ω_d = √(1/(LC) − (R/(2L))²), α = R/(2L) | rel 1e-3 |
| `transient/buck-ideal-ss` | `periodic_steady_state` | ideal buck PSS: V_out = D·V_in, I_L = V_out/R, ΔI_L, ΔV ≈ ΔI/(8 f C) | error estimate per value |
| `transient/half-bridge-ss` | `periodic_steady_state` | half bridge, R-L load to the midpoint: switch avg/RMS = mode-1 triangle forms | rel 1e-3 |
| `transient/energy-balance` | `periodic_steady_state` | buck with R_on, R_L, ESR: P_in − P_out − Σ losses = 0 | abs 1e-6·P_in |
| `transient/buck-mode1-vs-mode3` | `periodic_steady_state` | example-si-100v buck: mode-3 losses and T_j = `buck_losses` | rel 1e-3 (losses), abs 1e-3 K (T_j) |
| `transient/opamp-integrator` | `transient_simulate` (`op_amp`, ideal) | integrator ramp −V·t/(R·C), virtual ground, output current | rel 1e-9 |
| `transient/opamp-difference-amplifier` | `transient_simulate` (`op_amp`, ideal) | difference amplifier, matched and with 1 % mismatch on 100 V common mode | rel 1e-9 |
| `transient/opamp-single-pole-step` | `transient_simulate` (`op_amp` with `a_ol`, `gbw`, `r_out`) | closed-loop gain k·A/(1 + β·k·A) and time constant 1/(2π·GBW·(β·k + 1/A)) of the step response | rel 1e-4 at dt_max = τ/88; rel 1e-7 for the settled value (finite loop gain) |
| `transient/capacitive-divider-sine` | `transient_simulate` | sine source on C1 – C2 with R across C2 (loop of a source and capacitors only, #303): v_b(t) and source current vs. the closed form | rel 1e-7 at `rel_tol` 1e-8 |
| `transient/capacitive-divider-pulse` | `transient_simulate` | pulse source on the same divider: charge redistribution at the start and at every edge, decay between the edges | rel 1e-6 at dt_max = τ/1000 |
| `transient/opamp-charge-amplifier` | `transient_simulate` (`op_amp`, ideal) | charge amplifier C_s into the virtual ground, C_f ∥ R_f feedback (capacitor loop through the virtual short, #303): v_out(t), v_n, currents | rel 2e-7 at `rel_tol` 1e-8 |

The error order 2 under dt halving (error ratio ≈ 4) is not expressible as a JSON-pointer case;
it is checked in the core tests of P4-CORE-01 (#118) and the proptests of P4-VER-02 (#126).

## Proposed tool `transient_simulate`

Time-domain simulation of a netlist from given initial element states.

| Input field | Unit | Meaning |
|-------------|------|---------|
| `circuit.elements[]` | – | `{kind, name, nodes: [n+, n−], value field}`; node `"0"` is ground |
| ↳ `kind: "resistor"`, `r` | Ω | |
| ↳ `kind: "capacitor"`, `c`, `v0` | F, V | `v0` = v(n+) − v(n−) at t = 0 (default 0) |
| ↳ `kind: "inductor"`, `l`, `i0` | H, A | `i0` from n+ through the element to n− at t = 0 (default 0) |
| ↳ `kind: "voltage_source"`, `v` | V | DC, v(n+) − v(n−), active from t = 0 (a step when the states start at 0) |
| ↳ `kind: "vcvs"`, `control: [c+, c−]`, `gain` | – | v(n+) − v(n−) = gain·(v(c+) − v(c−)); no current into the control nodes (A3, #308) |
| ↳ `kind: "vccs"`, `control: [c+, c−]`, `gm` | S | gm·(v(c+) − v(c−)) flows from n+ through the source into n− |
| ↳ `kind: "op_amp"`, `nodes: [out, ref]`, `inputs: [in+, in−]` | – | ideal operational amplifier: v(in+) = v(in−), no input current; needs feedback |
| ↳ … with `a_ol`, `gbw`, `r_out` | –, Hz, Ω | open-loop gain a_ol/(1 + j·f·a_ol/gbw) and output resistance; built from the elements `<name>.gm`, `.r`, `.c`, `.buf`, `.ro` |
| `initial_state` | – | `"element_ic"`: start from `v0`/`i0`, no DC operating point (SPICE `UIC`) |
| `t_stop` | s | end time |
| `dt_max` | s | largest allowed time step; the case tolerances are written for this step |
| `probes[]` | – | `{name, kind: "voltage", nodes: [a, b]}` (v(a) − v(b)) or `{name, kind: "current", element}` (from the element's n+ to n−) |
| `sample_times[]` | s | times at which every probe is reported (interpolated if not on a step) |
| `measures[]` (optional) | – | `{name, kind: "ringdown", probe, final_value}`, see below |

Result: `samples.<probe>[k]` (V or A) at `sample_times[k]`; `measures.<name>.omega_d_rad_s`
(rad/s) and `.alpha_per_s` (1/s).

`ringdown` measure, for d(t) = x(t) − `final_value` of the probe x over [0, t_stop]:
ω_d = π / (mean spacing of successive zero crossings of d); α = −slope of the least-squares line
through (t_k, ln|d(t_k)|) at the extrema t_k of d (t = 0 included when it is an extremum). Both
are exact for a single damped mode e^(−αt)·cos(ω_d·t + φ), whose zero crossings and extrema are
spaced exactly π/ω_d.

## Proposed tool `periodic_steady_state`

Periodic steady state (PSS) of a converter template with ideal complementary switching (dead
time 0 in these cases), switching instants hit exactly (events), losses from the waveforms.

| Input field | Unit | Meaning |
|-------------|------|---------|
| `template` | – | `"buck"` or `"half_bridge"` (B6 follows in P4-CORE-04) |
| `v_in` (buck) / `v_dc` (half bridge) | V | DC input |
| `duty` | – | high-side on-time / period, 0 < D < 1, on-time first in the period |
| `f_sw` | Hz | switching frequency |
| `t_dead` | s | dead time (0 here) |
| `l`, `r_l` | H, Ω | buck output inductor and its series resistance |
| `c_out`, `esr` | F, Ω | buck output capacitor and its series resistance |
| `load` | – | buck: `{"r": Ω}` resistor or `{"i": A}` constant current sink across the output; half bridge: `{"to": "midpoint", "r": Ω, "l": H}` series R-L from the switch node to the midpoint of a split ideal DC link (two sources V_dc/2) |
| `high_side`, `low_side` | – | `{"r_on": Ω}` resistive switch (0 = ideal, short when on, open when off) or a library part id (`example-*`), then R_DS(on)(T_j) and E_on/E_off scaled linearly in \|i\| and V like mode 1 |
| `t_ambient`, `r_th_case_ambient` | °C, K/W | thermal path per switch, only with library parts; T_j from the period-average losses (thermal time constants ≫ T) |
| `dt_max` | s | largest time step |
| `ss_tol` | – | steady state when max \|x(t + T) − x(t)\| / max(\|x\|, 1) ≤ ss_tol over the states |

Result:

- `period_s` (s);
- `signals.<name>.{avg, rms, min, max, pp}` over one period (pp = max − min), unit of the
  signal. Buck: `i_l` (A, inductor), `v_out` (V, load voltage), `i_hs`, `i_ls`. Half bridge:
  `i_l` (A, load current, from the switch node to the midpoint), `i_hs`, `i_ls`. Switch current
  convention: `i_hs` flows from the positive rail through the high side into the switch node,
  `i_ls` from the negative rail (buck: ground) through the low side into the switch node, so
  `i_l = i_hs + i_ls` and both are positive in buck operation;
- `power.p_in_w` (W, average of v_in·i_in), `power.p_out_w` (W, average power into the load),
  `power.energy_residual_w` = `p_in_w − p_out_w − losses.total_w` (W);
- `losses.high_side` / `losses.low_side`: `{conduction_w, switching_w, t_j_c}` (W, W, °C; T_j
  only with library parts), `losses.inductor_w` (R_L·i_l²), `losses.esr_w` (ESR·i_C²),
  `losses.total_w` (sum of all), all period averages in W.

Switching energies of library parts follow the mode-1 commutation rule (issue #42, see
`topology/buck_oracle.py`): with positive valley and peak current the high side turns on hard at
the valley (E_on) and off hard at the peak (E_off); the low side switches at zero voltage.
