# CLLC, FHA, turns ratio 2: referral of the secondary tank

Status **`pending`** until V23-CORE-06 (#238) and V23-AI-01 (proposed tool `cllc_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_resonant.py`](../../../oracle/v23_resonant.py).

## Expected tool call

As `cllc-fha` with `n` = 2, `v_out` = 190 V, `l_r2` = 7.5 µH and `c_r2` = 150 nF. The stub gives
L_r2 and C_r2 on the secondary side (not referred).

## Derivation

Referred to the primary: n²·L_r2 = 30 µH and C_r2/n² = 37.5 nF (the primary tank),
n·V_out = 380 V, M = n·V_out/V_in = 0.95: the primary-referred circuit is exactly that of
`cllc-fha`. Therefore every primary-side quantity and the power are the same:
**P = 2986.379 W**, I_in = **7.465946 A**, primary tank RMS **9.252469 A**, magnetizing RMS
**2.254429 A**, primary switch RMS **6.542483 A**, `i_on_a` **−5.803667 A**, conduction
**2.140204 W**; the secondary currents are n times the referred ones:
I_out = 2·7.858891 = **15.717782 A**, secondary tank RMS 2·8.729033 = **17.458066 A**, secondary
switch RMS **12.344717 A**, conduction 17.458066²/2·0.05 = **7.619602 W**.

A model that uses L_r2, C_r2 as if referred (or refers them with n instead of n²) gives a
different tank and fails every value. The oracle asserts P(n = 2) = P(cllc-fha) to 1e-12.

## Tolerance

`rel_tol` 1e-6 (`f_r_hz` 1e-9): root of |H(R_ac)| = M as in `cllc-fha` (see there).
