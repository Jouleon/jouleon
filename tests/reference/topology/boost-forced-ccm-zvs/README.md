# Synchronous boost at light load: forced CCM with ZVS turn-on of the low side

Status **`active`** (V23-AI-01; was pending) until V23-CORE-02 (#234) and V23-AI-01 (proposed tool `boost_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_boost.py`](../../../oracle/v23_boost.py).
Boost counterpart of the active `topology/buck-forced-ccm-zvs`.

## Expected tool call

As `boost-ccm-sync`, with `i_out` = 0.25 A (12 V → 48 V, ΔI = 4 A, 200 kHz, 4 mΩ switches).

## Derivation

The synchronous boost keeps D = 1 − V_in/V_out = **0.75** at any load (both switches conduct
both ways). I_L = I_out/(1 − D) = **1 A**, so with ΔI = 4 A the current swings from
I_v = **−1 A** to I_p = **3 A**: it reverses during the high-side interval.

- Low side: turns on at i = −1 A, i.e. its current flows source → drain at turn-on: the
  negative inductor current has charged the switch node to V_out and discharged the low side's
  output capacitance, so the turn-on is at zero voltage: **`i_on_a` = −1 A (ZVS)**. It turns off
  hard at **3 A**. I_avg = 0.75·1 = **0.75 A**, mean square 0.75·(1 + 16/12) = 1.75 A²,
  I_rms = **1.322876 A**, conduction 1.75·0.004 = **7.0 mW**.
- High side (drain → source = −i_L): on at **−3 A** (ZVS through its body diode), off at
  **+1 A**: at the end of its interval the current flows drain → source, so the commutation to the
  low side is hard on the high side. I_avg = −0.25·1 = **−0.25 A**, mean square
  0.25·2.3333 = 0.583333 A², I_rms = **0.763763 A**, conduction **2.3333 mW**.

## Tolerance

`rel_tol` 1e-9 (closed form). The case fails a model that clamps the inductor current at zero
(DCM) for a synchronous boost, or that assumes hard turn-on regardless of the current sign.
