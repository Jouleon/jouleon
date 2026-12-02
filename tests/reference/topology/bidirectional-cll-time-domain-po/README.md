# Bidirectional CLL at the nominal point of Hillers/Christen/Biela 2012 (PO mode)

Status **`active`** (V23-AI-03): tool `periodic_steady_state` with `"template":
"bidirectional_cll"`, `dt_max` = 7 ns, `ss_tol` = 1e-9, `k_snubber` = 1e-8,
`secondary_leakage_rel` = 1e-6 (as `bidirectional-cll-time-domain`, see there for these two
numerical parameters and [`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py).

## Operating point

V_in = 450 V, V_out = 48 V (the paper's V_dc and V_bat), n = 12.5, so M = n·V_out/V_in =
1.3333 (boost operation of the tank), f_sw = 127 kHz (f_n = 0.906313, below resonance), tank
L_s = L_p = 172 µH, C_s = 7.5 nF, no dead time, near-ideal switches.

## Why this point

- FHA has **no solution** here: at f_n = 0.906 the largest FHA gain (no load, Q → 0) is
  1/(1 + (1/k)(1 − 1/f_n²)) = 1/0.782574 = **1.2778 < 1.3333**. The exact circuit reaches
  M = 1.333 because below resonance the rectifier blocks for part of each half period (PO mode,
  X. Fang, H. Hu, Z. J. Shen, I. Batarseh, "Operation mode analysis and peak gain
  approximation of the LLC resonant converter", IEEE Trans. Power Electron. 27(4), 2012): the tank then resonates with
  L_s + L_p, which FHA does not model.
- The exact power at 127 kHz, **1683.03 W**, is close to the paper's rated 1.65 kW at
  450 V / 48 V; the paper's 140 kHz is (within 0.1 %) the series resonance, where M = 1 for
  every load and the power at M = 1.333 is not defined.

## Results (exact model of `bidirectional-cll-time-domain`)

| Quantity | Value |
|----------|-------|
| P_out, I_out, I_in | **1683.029 W**, **35.063095 A**, **3.740063 A** |
| tank RMS, magnetizing RMS | **5.696946 A**, **3.900163 A** |
| transformer secondary RMS, secondary switch RMS | **42.636672 A**, **30.148680 A** |
| primary switch RMS, i_on | **4.028349 A**, **−5.810755 A** (ZVS) |
| rectifier | conducts (r = +1) from the bridge edge for 3.4661 µs, blocks for the last 11.96 % of the half period |

Initial state: i_s = i_m = −5.810755 A (the rectifier is blocked at the bridge edge, so the
tank and magnetizing currents are equal), v_c = −981.644 V. Power balance to 1e-10, RK4 check
as in the other case.

## Tolerance

`rel_tol` 5e-3 (`f_r_hz` 1e-9). Here (f/P)·dP/df = **−226**: at `dt_max` = 7 ns the
trapezoidal frequency shift (3.2e-6) moves P by 7.3e-4; the end of rectifier conduction is
a diode event, which the circuit solver locates exactly. 5e-3 is seven times that budget; it is
still far tighter than any first-harmonic estimate (none exists).

## Numerical parameters of the circuit template

As in `bidirectional-cll-time-domain`: `k_snubber` = 1e-8 and `secondary_leakage_rel` = 1e-6.
With the template defaults (1e-4 each) the power is 1663 W (−1.2 %, the snubber delays the end
of rectifier conduction), and with `k_snubber` alone at 1e-8 it is 1696 W (+0.77 %): the
default secondary leakage moves this point as well, so both parameters are needed. With both the
power is 1681.64 W (−8.2e-4) and the largest deviation of the checked quantities 8.2e-4 (tolerance
5e-3). The tool may report "diode events were applied up to one step late" at `dt_max` = 7 ns
(the end of rectifier conduction is a diode event); halving `dt_max` moves the power by
+4.5e-4 towards the oracle value.
