# Push-pull with synchronous rectifier, low duty

Status **`active`** (V23-AI-01; was pending) until V23-CORE-05 (#237) and V23-AI-01 (proposed tool `push_pull_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_push_pull.py`](../../../oracle/v23_push_pull.py).

## Expected tool call

`v_in` = 48 V, `v_out` = 5 V, `i_out` = 20 A, `n` = 4, `i_ripple` = 6 A, `f_sw` = 200 kHz,
`switches_device` R_DS(on) = 15 mΩ, `rectifier_device` (synchronous MOSFETs) R_DS(on) = 3 mΩ,
`t_j` = 25 °C.

## Derivation

Model of `push-pull-diode`; the synchronous rectifier carries the same currents source → drain,
so its drain → source values are negative.

1. D = 4·5/96 = **0.208333**; I_in = 2·D·I_out/n = **2.083333 A** (100 W/48 V).
2. Output current 17 A ↔ 23 A; mean square 400 + 36/12 = 403 A².
3. Switch: I_avg = **1.041667 A**, I_rms = √(0.208333·403)/4 = **2.290720 A**, on at
   **4.25 A**, off at **5.75 A**, blocking **96 V**, conduction **78.711 mW**.
4. Synchronous rectifier half: I_avg = **−10 A**, I_rms² = 403·(D/2 + ¼) = 142.729 A²,
   **I_rms = 11.946931 A**, on at **−11.5 A** (ZVS: the current flows source → drain),
   off at **−8.5 A**, blocking 2·48/4 = **24 V**, conduction 142.729·0.003 = **0.428188 W**.

## Tolerance

`rel_tol` 1e-9 (closed form).
