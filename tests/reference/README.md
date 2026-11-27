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

## Cases

| Id | Status | Tool | Checks |
|----|--------|------|--------|
| `topology/buck-48v-12v-20a-si` | active | `buck_losses` | RMS split, linear E_sw scaling, T_j fixed point |
| `topology/buck-zero-ripple` | active | `buck_losses` | ΔI = 0: I_rms = I·√D, I·√(1 − D) (GaN) |
| `topology/buck-sic-reference-point` | active | `buck_losses` | P_sw = f·(E_on + E_off) at the datasheet point; D = 0.5 (SiC) |
| `topology/buck-zero-current` | active | `buck_losses` | I = 0: all losses 0, T_j = T_a |
| `topology/buck-forced-ccm-zvs` | active | `buck_losses` | negative valley current: ZVS turn-on, RMS with ΔI > 2I |
| `topology/buck-runaway` | pending | `buck_losses` | R·P_c0·α ≥ 1 → error (`expect_error`) |
| `topology/half-bridge-dcdc-d05` | pending | `half_bridge_losses` | DC-DC half bridge, D = 0.5, buck mode: equal RMS currents, HS switches hard |
| `topology/half-bridge-dcdc-reverse` | pending | `half_bridge_losses` | DC-DC half bridge, I < 0 (boost mode): hard switching moves to the LS (mirror of the buck case) |
| `topology/b6-spwm-igbt` | pending | `b6_losses` | IGBT/diode application-note formulas |
| `thermal/coupled-closed-form` | active | `buck_losses` (low side) | linear-TC fixed point, loop gain 0.40 |
| `thermal/foster-step` | pending | `thermal_impedance` | Z_th(t) of a Foster network, limits |
| `thermal/rc-step` | pending | `thermal_step_response` | single RC step response |
| `thermal/foster-cauer` | pending | `foster_to_cauer` | exact Cauer elements, R_th and Z_th(t) preserved |
| `thermal/shared-heatsink` | pending | `shared_heatsink_temperatures` | 2 devices on one sink, fixed losses |
| `thermal/shared-heatsink-coupled` | pending | `shared_heatsink_temperatures` | multi-device electro-thermal fixed point |
| `thermal/shared-heatsink-runaway` | pending | `shared_heatsink_temperatures` | coupled runaway (ρ = 1.34) → error (`expect_error`) |

Tool names and fields of pending cases are proposals written before the tools exist. The PR that
adds a tool may rename fields (and then updates `input` and the JSON pointers of the case), but
never the physical inputs or the expected values; it switches the status to `active`.

## Oracles

`oracle.py` in a case folder recomputes the expected values independently (NumPy/SciPy, no
Jouleon) and compares them with `case.json`: exit code 0 when all agree, 1 otherwise.
Shared helpers: `oracle_util.py` (load, compare, report), `topology/buck_oracle.py` (buck from
first principles), `thermal/thermal_oracle.py` (state-space step responses, exact Foster→Cauer,
nodal solve). Run one with `python3 tests/reference/<id>/oracle.py`; packages:
`pip install numpy scipy` (pinned versions follow with `tests/oracle/requirements.txt`).

## Expected errors (`expect_error`, proposal)

Some physics must produce an error instead of a number (thermal runaway). Such cases set
`"expect_error": true` and an empty `expected` list. The current runner cannot check this yet,
so these cases are `pending`; proposed rule for the runner: the case passes if and only if the
tool returns an error.
