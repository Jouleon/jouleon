# Python oracles

Independent recomputation of the expected values of the reference cases in
[`tests/reference/`](../reference/). An oracle is a small NumPy/SciPy script that derives the
numbers of one case from first principles and compares them with the case's `case.json`.
It never imports, links or runs Jouleon: that is the point of an oracle (rule 5 in
[AGENTS.md](../../AGENTS.md), principle 1 in
[physics-validation.md](../../docs/agents/verification/physics-validation.md)).

Owner: the `physics-verifier` role.

## Setup

Pinned interpreter: **CPython 3.15**, with the NumPy and SciPy versions of `requirements.txt`.
With [uv](https://docs.astral.sh/uv/) no setup is needed; it fetches the interpreter and the
packages into its cache:

```bash
uv run --no-project --python 3.15 --with-requirements tests/oracle/requirements.txt \
  python tests/oracle/run_all.py
```

Without uv:

```bash
python3.15 -m venv .venv && . .venv/bin/activate   # optional, .venv is git-ignored
pip install -r tests/oracle/requirements.txt                   # numpy, scipy (pinned)
```

Python ≥ 3.10 still works (the scripts use nothing newer), but recorded results refer to the
pinned version. NumPy and SciPy are BSD-3-Clause; they are test tools only and never part of
the product.

### Recorded runs

| Date | Interpreter | NumPy, SciPy | Result |
|------|-------------|--------------|--------|
| 2026-12-02 (V23-VER-02 part 2, #239) | CPython 3.13.18 (system) | 2.5.3, SciPy not installed | the 7 `v23_*.py` oracles and `topology/full-bridge-psfb-duty-loss-zero-ripple/oracle.py` pass (434 values: boost 43, DAB 85 with the new `dab-sps-zvs-boundary`, flyback 47, full bridge 42, push-pull 30, resonant 66, transformer 99, PSFB zero ripple 22). `v23_flyback.py` failed 1 value before this run: V23-AI-01 renamed the `flyback-ccm` path `/i_m_avg_a` to `/i_m_on_avg_a` in `case.json` only; the oracle now computes the on-time mean |
| 2026-12-02 (V23-VER-02, #239) | CPython 3.13.18 (system) | 2.5.3, SciPy not installed | the 7 new `v23_*.py` oracles pass (384 values: boost 43, DAB 57, flyback 47, full bridge 42, push-pull 30, resonant 66, transformer 99; NumPy only, about 90 s together). `run_all.py` not recorded: the SciPy-based oracles need SciPy, which this machine lacks |
| 2026-12-01 (V20-VER-01, #201) | CPython 3.13.18 (uv); 3.15 not used | 2.5.3, 1.18.1 | `run_all.py`: 99 of 101 pass, including the 27 new V2.0 oracles. The 2 failures predate v2.0 (commit 907affc): `field2d/f5-round-wire-sine-vs-bessel(-x5)` store `/fundamental/r_loss_ohm_per_m` that their oracle does not compute; 2·P̄/Î² of the oracle differs from the stored value by 0.25 % / 0.68 %, so the definition needs the field2d owner (follow-up) |
| 2026-11-29 (P5-VER-02, #136) | CPython 3.15.0b4 (uv build `cpython-3.15.0b4-linux-x86_64-gnu`, Clang 22.1.3); no final 3.15 release was available through uv | 2.5.3, 1.18.1 (binary wheels for cp315) | `run_all.py`: all 51 oracles pass (45 existing ones, the 3 `topology/b6-*` ones with the `reverse_recovery_w` keys, and 6 new magnetics cases) |
| before (#127, noted in #132) | CPython 3.13 (no CPython 3.15 in the cloud uv then) | not recorded | all oracles passed |

Re-run on the final CPython 3.15 release when uv offers it and add a row.

## Run

```bash
python3 tests/oracle/buck_48v_12v_20a_si.py   # one oracle
python3 tests/oracle/run_all.py               # all oracles, incl. tests/reference/**/oracle.py
                                              # (prints the interpreter and package versions first)
```

Exit code 0: every expected value of the case agrees with the oracle. Exit code 1: at least one
value differs (the report prints got / expected / deviation per JSON pointer). Any other non-zero
code is a Python error in the oracle itself.

The oracles do not run in `scripts/check.sh` or CI yet (no Python in the Rust job); run them when
you add or change a case.

## Files

| File | Content |
|------|---------|
| `requirements.txt` | Pinned NumPy and SciPy versions |
| `oracle_common.py` | Standard-library helpers: load a `case.json`, resolve JSON pointers, compare with a tolerance, print the report and exit code |
| `run_all.py` | Runs every oracle in this folder and every `tests/reference/**/oracle.py` |
| `buck_48v_12v_20a_si.py` | Oracle for [`topology/buck-48v-12v-20a-si`](../reference/topology/buck-48v-12v-20a-si/) |
| `optimizer_closed_forms.py` | Numerical check of the optimizer closed forms a·x + b/x and n* = I·√(R/P_sw) (issue #193; no tool case, see [`optimize/README.md`](../reference/optimize/README.md)) |
| `v23_common.py` | Helpers of the V2.3 oracles (NumPy only): piecewise-linear mean/RMS, sampled quadrature, `assert_close`, matrix exponential, a piecewise-LTI event integrator with Newton shooting on the half-wave symmetry, `check_cases` |
| `v23_resonant_lib.py` | FHA and exact time-domain models of the CLL/LLC and CLLC converters |
| `v23_boost.py`, `v23_dab.py`, `v23_full_bridge.py`, `v23_flyback.py`, `v23_push_pull.py`, `v23_resonant.py` | Oracles of the V2.3 topology cases (`tests/reference/topology/README.md`): closed form plus a simulated waveform or exact time-domain route each |
| `v23_resonant_switching.py` | Switched current of the resonant converters in mode 1 (V23-CORE-08): FHA tank current at the switching instant against the exact circuit and the magnetizing peak at three points (no case; checks the deviations stated in `topology/resonant.rs`) |
| `v32_resonant_resistive.py` | CLLC and bidirectional CLL with R_DS(on) in the tank, exact steady state in flux linkages (cases `topology/*-exact*`) |
| `v32_push_pull_leakage.py` | Turn-on energy of the push-pull through the leakage (`topology/push-pull-leakage`) |
| `v40_commutation_losses.py` | Switching energies over the temperature, turn-on, recovery and capacitive loss of the flyback, recovery of the full bridge (cases `topology/boost-switching-temperature`, `buck-shared-heatsink-switching-tc`, `flyback-ccm-recovery-c-oss`, `full-bridge-psfb-recovery*`; switching loss of `flyback-ccm-clamp-reset`) |
| `v50_freewheel_turn_on.py` | Turn-on energy that fits the freewheeling device: edges and partner from a sampled period (cases `topology/boost-schottky-turn-on*`, `buck-gan-turn-on`) |
| `v23_transformer.py` | Oracle of the `transformer/*` cases: eigen solution or phasors, RK4 and matrix-exponential cross-checks, trapezoidal error budget at the case's `dt_max` |
| `v38_control_design.py` | Oracle of the `control/*` cases and of `tests/control_design.rs` in jouleon-core: finite-difference linearisation of the switched converter, eigenvalues of the closed loop, frequency sweep |

## Where an oracle lives

- **Here** (`tests/oracle/<case_name>.py`), when it is shared infrastructure or reproduces a case
  written before oracles existed.
- **In the case folder** (`tests/reference/<area>/<case>/oracle.py`), when the case needs a
  script for its expected values (see
  [reference-cases.md](../../docs/agents/verification/reference-cases.md)). It follows the same
  contract (compare with `case.json`, exit 0/1) so `run_all.py` picks it up.

## Writing an oracle

1. **Independent route.** Prefer a route that differs from the case README's closed form:
   numerical integration of the waveform instead of an RMS formula, a root finder instead of a
   fixed-point closed form, a matrix solve instead of hand algebra, an ODE integration instead of
   an exponential. Evaluate the closed form too and `assert` that both agree (self-check).
2. **Inputs from `case.json`.** Read the tool input from the case, so the oracle and the case
   cannot drift apart. Device data of library parts (e.g. `example-si-100v`) are restated in the
   script as input data with their units; they are generic example values, never datasheet
   values of real parts.
3. **Tool-shaped result.** Build a dict with the same structure as the tool result, so the case's
   JSON pointers apply unchanged; compare with `oracle_common.compare`.
4. **Own tolerance.** Compare with the oracle's tolerance, not the case's: the case tolerance
   budgets for Jouleon's solver (e.g. its fixed-point stop criterion), while a closed-form oracle
   should agree with closed-form case values to about 1e-9 relative. Write the reason next to the
   constant.
5. **SI units** in all variables, temperatures in °C, differences in K, like the Rust code.
6. **NumPy/SciPy and the standard library only.** A new package needs a reason and a permissive
   licence, and goes into `requirements.txt` with a pinned version.

## Current oracles

### `buck_48v_12v_20a_si.py`

Synchronous buck, 48 V → 12 V, 20 A, 4 A ripple, 200 kHz, two `example-si-100v`, 2 K/W
case–ambient each, 40 °C ambient.

| Quantity | Case derivation (README) | Oracle route |
|----------|--------------------------|--------------|
| Duty | D = V_out/V_in | volt-second balance (same) |
| Switch RMS currents | D·(I² + ΔI²/12), (1 − D)·(I² + ΔI²/12) | `scipy.integrate.quad` of i_L(t)² over on- and off-time, closed form as self-check |
| High-side switching | f·(E_on·I_valley + E_off·I_peak)/I_ref · V_in/V_ref | valley and peak read from the same waveform function |
| Junction temperatures | closed form of the linear fixed point | `scipy.optimize.brentq` on T − T_a − R_th,ja·P(T) = 0, closed form as self-check |

Tolerance 1e-9 relative (1e-12 absolute for the zero low-side switching loss): quadrature and
root finder run to about 1e-13, so the remaining difference is floating-point rounding.
Result at the time of writing: all 8 values agree to ≤ 1.2e-16 relative.
