# Synchronous boost in CCM (template defaults)

Status **`active`** (V23-AI-01; was pending) until V23-CORE-02 (#234) and V23-AI-01: proposed tool `boost_losses`, see
[`../README.md`](../README.md) for the interface, sign conventions and the ZVS encoding.
Oracle: [`tests/oracle/v23_boost.py`](../../../oracle/v23_boost.py).

## Expected tool call

`boost_losses` with the stub fields `v_in` = 12 V, `v_out` = 48 V, `i_out` = 5 A,
`i_ripple` = 4 A (peak-to-peak inductor ripple), `f_sw` = 200 kHz, inline
`low_side_device` / `high_side_device` (generic: R_DS(on) = 4 mΩ, no temperature coefficient),
`t_j` = 25 °C. The high side is a synchronous rectifier (drain at the output).

## Model and source

Ideal synchronous boost (Erickson & Maksimović, *Fundamentals of Power Electronics*, 3rd ed.,
ch. 2): volt-second balance on L gives V_in·D = (V_out − V_in)(1 − D), M = 1/(1 − D). Both
switches conduct in both directions, so the converter stays in CCM at any load. The inductor
current is a triangle with average I_L = I_out/(1 − D) (charge balance on the output: the
high side delivers I_L during (1 − D)·T) and peak-to-peak ripple ΔI.

## Derivation

1. D = 1 − 12/48 = **0.75**.
2. I_L = 5/0.25 = **20 A**, valley I_v = 18 A, peak I_p = 22 A.
3. Mean square of the triangle over any ramp: I_L² + ΔI²/12 = 400 + 1.3333 = 401.3333 A².
   - Low side (on during D·T, drain → source = +i_L): I_avg = D·I_L = **15 A**,
     I_rms = √(0.75·401.3333) = **17.349352 A**, turn-on at the valley **18 A** (hard),
     turn-off at the peak **22 A**, conduction 0.75·401.3333·0.004 = **1.204 W**.
   - High side (on during (1 − D)·T, current source → drain): I_avg = −(1 − D)·I_L = **−5 A**,
     I_rms = √(0.25·401.3333) = **10.016653 A**, turn-on at **−22 A** (ZVS: its body diode
     carries the current when the low side turns off), turn-off at **−18 A**, conduction
     **0.401333 W**.
4. Blocking voltage of both switches V_out = **48 V**.
5. Power balance (oracle check): V_in·I_L = 240 W = V_out·I_out.

## Oracle route

The inductor current is integrated on a 10⁶-point grid from the piecewise-constant v_L with
the switching instant placed exactly; D from periodicity (bisection), L from the simulated
ripple, the level from ⟨i_HS⟩ = −I_out; averages and RMS values by trapezoidal quadrature. Both
routes agree to 5e-5 (grid error O(1/N) of a current jump inside one cell).

## Tolerance

`rel_tol` 1e-9: closed-form arithmetic. A model that adds dead time or device voltage drops to
the duty is a different model and should expose those as inputs; with the ideal inputs here the
numbers are exact.
