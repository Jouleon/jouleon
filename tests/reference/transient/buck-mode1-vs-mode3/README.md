# Buck losses: mode 3 (waveforms) vs. mode 1 (closed form)

Status **`pending`**: tool `periodic_steady_state`, template `buck` with library parts and T_j
coupling (P4-CORE-03, P4-AI-01; proposal in [`../README.md`](../README.md)).

## Input

The operating point of [`topology/buck-48v-12v-20a-si`](../../topology/buck-48v-12v-20a-si/):
V_in = 48 V, D = 0.25, f_sw = 200 kHz, both switches `example-si-100v` (generic example part,
no real datasheet), 2 K/W case-ambient each, 40 °C. Mode-3 circuit: L = 11.25 µH so that
ΔI = (48 − 12)·0.25/(L·f_sw) = 4 A, R_L = 0, C = 100 µF, ESR = 0, constant 20 A current sink as
load (so Ī_L = 20 A exactly), no dead time. dt_max = 5 ns, ss_tol = 1e-9.

## Expected values

The `buck_losses` results of `topology/buck-48v-12v-20a-si` (see its README; reproduced by
`topology/buck_oracle.py`): HS conduction 0.4998443 W, HS switching 7.5264 W, T_j,HS 60.06561 °C,
LS conduction 1.3590553 W, LS switching 0, T_j,LS 43.39764 °C, total 9.3852996 W.

## Tolerances

Mode 1 idealises the waveform: lossless volt-second balance (D = V_out/V_in) and straight
current segments. Mode 3 resolves (a) the R_DS(on) drops, which lower V_out to 11.907 V but
leave the inductor voltage V_in − i·R_hs − v_out ≈ (1 − D)·V_in, so ΔI rises by only 1.5e-4;
(b) the exponential curvature of the segments (τ = L/R_on ≈ 2 ms ≫ T = 5 µs); (c) the output
ripple ΔV = ΔI/(8 f C) = 25 mV. The exact mode-3 solution (oracle) deviates by:

| Value | Deviation |
|-------|-----------|
| HS conduction | +5.4e-5 |
| HS switching | +1.4e-5 (peak 22.0006 A, valley 18.00002 A) |
| T_j,HS | +3.3e-4 K |
| LS conduction | −1.5e-5 |
| T_j,LS | −5.1e-5 K |
| total | +1.2e-5 |

Tolerances rel **1e-3** for losses and the total (issue #121: "within 1e-3"), abs **1e-3 K** for
T_j (issue #121), abs 1e-12 W for the zero LS switching loss: the losses keep about 20× the
model difference, T_j 3× (T_j,HS uses 33 % of its budget), leaving room for the tool's waveform resolution (commutation currents read
at the event, RMS from the stepped waveform). A larger difference means the mode-3 loss
extraction or the T_j coupling disagrees with mode 1.

## Oracle

`oracle.py` takes two independent routes: mode 1 by `topology/buck_oracle.py` (must reproduce
case.json to 1e-9) and mode 3 by the exact PWL steady state (transient_oracle.py) with
R_DS(on)(T_j), switching energies at the simulated valley/peak currents and a T_j fixed-point
loop over the period-average losses; the mode-3 result is compared with the case tolerances.
