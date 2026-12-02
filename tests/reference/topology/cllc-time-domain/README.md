# CLLC, exact periodic steady state (template tank)

Status **`active`** (V23-AI-03): tool `periodic_steady_state` with `"template": "cllc"`,
`t_dead` = 0, `dt_max` = 6.5 ns, `ss_tol` = 1e-9, `k_snubber` = 1e-8 (see below), near-ideal
switches (R_DS(on) = 1 µΩ as inline MOSFET values), the operating point of `cllc-fha`. Result
paths: [`../README.md`](../README.md). Oracle: [`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py).

## Exact model

States referred to the primary: x = [i₁ (L_r1), v_c1, i₂' (n²·L_r2, towards the rectifier),
v_c2' (C_r2/n²)], magnetizing current i_m = i₁ − i₂'. Rectifier conducting (r = ±1):
(L_r1 + L_m)·i₁' − L_m·i₂' = v_ab − v_c1 and L_m·i₁' − (L_m + L_r2')·i₂' = v_c2' + r·n·V_out;
rectifier blocking (i₂' = 0): (L_r1 + L_m)·i₁' = v_ab − v_c1. Matrix exponential per mode,
events on the exact solution, Newton shooting on x(T/2) = −x(0), as for the CLL.

## Results

| Quantity | Exact | FHA (`cllc-fha`) |
|----------|-------|------------------|
| P_out | **1721.534 W** | 2986.379 W (+73 %) |
| I_out, I_in | **4.530353 A**, **4.303835 A** | 7.8589 A, 7.4659 A |
| primary / secondary tank RMS | **5.829951 A**, **4.955424 A** | 9.2525 A, 8.7290 A |
| magnetizing RMS | **2.277057 A** | 2.2544 A |
| primary switch RMS, i_on | **4.122398 A**, **−6.022234 A** (ZVS) | 6.5425 A, −5.8037 A |
| secondary switch RMS | **3.504014 A** | 6.1724 A |
| rectifier | conducts the whole half period (r = −1 for the first 0.118 µs) | – |

Initial state (bridge steps to +V_in): i₁ = −6.022234 A, v_c1 = −177.113 V,
i₂' = −2.257967 A, v_c2' = −182.875 V. Power balance to 1e-10.

## Tolerance

`rel_tol` 1e-3 (`f_r_hz` 1e-9): (f/P)·dP/df = **−33**; the trapezoidal frequency shift at
`dt_max` = 6.5 ns ≈ T_r/1025 is 3.1e-6 → 1.0e-4 in P. See `bidirectional-cll-time-domain` for
the argument.

## Snubber of the circuit template (`k_snubber` = 1e-8)

The core template of the CLLC (`CllcTemplate`) puts a small numerical snubber across the
receiving bridge (stiff diode loop, see its docs): the rectifier commutation is delayed by about
√`k_snubber`, which raises the power at this tank-sensitive point ((f/P)·dP/df = −33). The case
therefore passes a small `k_snubber` instead of the core default 1e-4 (a tolerance wide enough
for the default, 7 %, would no longer separate the exact circuit from the FHA, +73 %). Measured
deviation of `/p_out_w` from the oracle value (`dt_max` = 6.5 ns, tool run in release mode):

| `k_snubber` | 1e-4 (default) | 1e-5 | 1e-6 | 1e-7 | **1e-8** |
|-------------|----------------|------|------|------|----------|
| P_out − 1721.534 W, relative | +6.9 % | +2.2 % | +0.69 % | +0.21 % | **+0.059 %** |

The deviation falls with √k as expected; with 1e-8 every checked quantity is within 6e-4 of the
oracle (tolerance 1e-3). Smaller values (5e-9 and below) make the circuit so stiff that the step
control gives up (`time step too small`), so 1e-8 is the practical limit of the template.
An extrapolation k → 0 from two runs is not used: it would need arithmetic on results in the
tool layer, and the single run is inside the tolerance.
