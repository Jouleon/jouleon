# B6 inverter on a shared heat sink with a temperature-dependent device

Status **`active`** (task P1-VER-05, tool `b6_thermal`). Found in the physics review of #60:
[`../b6-shared-heatsink`](../b6-shared-heatsink/README.md) uses a temperature-independent device,
so its fixed point converges in one step and the temperature-coefficient path of the coupled
solve is not tested.

## Setup

| Quantity | Value |
|----------|-------|
| V_dc, Î, m, cos φ, f_sw | 600 V, 100 A, 0.8, 0.85, 16 kHz |
| Device | library `example-igbt-1200v-100a` (`device_id`, generic example values, not a datasheet) |
| T_a | 45 °C |
| R_th,sa | 0.10 K/W |
| each IGBT: R_th,jc, R_th,cs | 0.30 K/W (= Σ R_i of the record's Z_th,jc), 0.10 K/W |
| each diode: R_th,jc, R_th,cs | 0.50 K/W (= Σ R_i of the record's Z_th,jc), 0.15 K/W |

Note: the issue text named `example-igbt-1200v`, but that record carries no temperature
coefficients (it holds the inline values of `b6-spwm-igbt`). The record with TCs is
`example-igbt-1200v-100a`, so the case uses it.

Record values (from `crates/jouleon-library/src/lib.rs`, `builtin_igbts`), typed into
`oracle.py` by hand:

| | V_0 at 25 °C | TC of V_0 | r at 25 °C | TC of r | E at 600 V, 100 A, 125 °C | K_i | K_v | TC_E |
|-|-|-|-|-|-|-|-|-|
| IGBT | 0.8 V | −1 mV/K | 10 mΩ | +0.4 %/K | E_on + E_off = 2 + 3 mJ | 1.0 | 1.4 | +0.3 %/K |
| diode | 1.0 V | −2 mV/K | 8 mΩ | +0.2 %/K | E_rec = 1 mJ | 0.6 | 0.6 | +0.6 %/K |

The record also carries sampled `e_on_table`/`e_off_table`. Neither the core B6 model nor
`b6_thermal` reads them today (they use the scaling law). At 600 V the tables follow the same
law between 25 and 125 °C, and T_j,IGBT here is 124.97 °C, so a later switch to the tables
should change the IGBT switching loss only by the interpolation error; check this case if
it moves.

## Model (what the oracle evaluates)

On-state: v = V_0(T_j) + r(T_j)·i with V_0(T_j) = V_0,ref + TC_V·(T_j − T_ref) (absolute, V/K) and
r(T_j) = r_ref·(1 + TC_r·(T_j − T_ref)) (relative, 1/K), as decided for the core (PR #36).
Switching energy per event: E(i, V, T_j) = E_ref·(i/I_ref)^K_i·(V/V_ref)^K_v·(1 + TC_E·(T_j − T_E,ref))
(Wintrich et al., *Application Manual Power Semiconductors*, 2nd ed., SEMIKRON 2015, §3.3).

Losses of one device at its junction temperature, sine PWM with upper duty d(θ) = ½(1 + m·sin θ)
and phase current i(θ) = Î·sin(θ − φ), averaged over one output period:

- IGBT conduction: (1/2π)∫_{φ}^{φ+π} d(θ)·[V_0·i + r·i²] dθ; diode with 1 − d(θ).
- Switching: f_sw·(1/2π)∫_{φ}^{φ+π} E(i(θ), V_dc, T_j) dθ (every switching instant of the
  conducting half wave). For K_i ≠ 1 (diode, 0.6) this is the exact average of i^K_i, which the
  core writes with a Gamma-function half-wave factor; the oracle integrates it directly.

Thermal network: junction k –R_th,jc– case k –R_th,cs– common sink –R_th,sa– ambient.
Steady state: T_j = T_a + Z·P(T_j), Z the 12×12 transfer matrix of the network (junction rises
per W into each junction). The losses depend on T_j through all three TCs, so this is a coupled
nonlinear system (loop gain about 0.15: dP_IGBT/dT_j ≈ 0.13 W/K, dP_diode/dT_j ≈ 0.03 W/K).

## Result

T_j,IGBT = 124.97 °C, T_j,diode = 107.54 °C, T_s = 96.91 °C, P_total = 519.07 W
(IGBT 44.69 + 25.46 W, diode 11.12 + 5.24 W).

Sensitivity: evaluating the same point without temperature coefficients gives P_total = 493.3 W
and T_j,IGBT = 120.2 °C (−5.0 % and −4.8 K), so a lost or mis-signed TC, or losses evaluated at
the wrong device's temperature, fails the case by orders of magnitude. The IGBT and diode paths
differ (T_j 125 vs. 108 °C), so swapping the IGBT (0–5) and diode (6–11) blocks is visible too.
All six IGBTs (and all six diodes) still see the same losses by the symmetry of sine PWM; an
upper/lower swap within a class cannot be detected with this tool, whose thermal paths are per
class.

Loss fields per device: IGBTs `switching_w` (E_on + E_off) and `reverse_recovery_w` = 0; diodes
`reverse_recovery_w` (E_rec). The case reads the diode recovery loss under `reverse_recovery_w`;
the deprecated diode alias `switching_w` (removed after one release, P4-AI-01, #132) is not used.

## Tolerance

rel 1e-6. The core stops its fixed point when the residual max|T_a + Z·P(T_j) − T_j| < 1e-6 K;
with the loop gain ρ ≈ 0.15 the distance to the exact fixed point is ≤ ρ/(1 − ρ)·1e-6 K ≈ 2e-7 K,
i.e. ~2e-9 relative on temperatures and losses. 1e-6 leaves a factor of about 500. Observed
deviation of the tool from the oracle: ≤ 6e-11 relative.

## Oracle

`oracle.py` computes every loss by `scipy.integrate.quad` from the record values above and
solves the 12 junction temperatures as a root of T_j − T_a − Z·P(T_j) with
`scipy.optimize.root` (hybrid Powell, accepted at a residual < 1e-10 K), with Z from a dense
nodal solve of the 25-node network. It does not call Jouleon and does not use the core's
fixed-point iteration or half-wave factor. It asserts the sensitivity statements above.
