# Buck ripple from the inductance L

Status **`pending`** until BETA-CORE-01 (#146, scope 2) and BETA-AI-01 (#149) add `l` to
`buck_losses`. Written test first in BETA-VER-01 (#148).

## Proposed interface

`buck_losses` gains an optional input `l` (inductance in H, finite, > 0) as an alternative to
`i_ripple`; the result gains `i_ripple_a` (peak-to-peak ripple in A that was used, from either
input). Both given and different: tool error (case
[`buck-ripple-from-l-inconsistent`](../buck-ripple-from-l-inconsistent/)). The implementing PR may
rename the fields (and then updates `input` and the pointers), never the values.

## Input

The operating point of [`buck-48v-12v-20a-si`](../buck-48v-12v-20a-si/) (48 V → 12 V, 20 A,
200 kHz, two `example-si-100v`, 2 K/W case-ambient each, 40 °C), but L = 15 µH instead of
i_ripple = 4 A.

## Derivation

Ideal CCM volt-second balance: D = V_out/V_in = 0.25, the inductor sees V_in − V_out = 36 V
for D·T, so

ΔI = (V_in − V_out)·D/(L·f_sw) = 36·0.25/(15·10⁻⁶·2·10⁵) = **3 A** (exact in binary up to one
rounding). CCM holds: ΔI/2 = 1.5 A < 20 A.

With ΔI = 3 A the losses follow from the first-principles model of
[`../buck_oracle.py`](../buck_oracle.py) (RMS by quadrature of the triangle current, energies at
the commutation currents 18.5 A / 21.5 A scaled linearly, R_DS(on)(T_j) fixed point):

| Value | ΔI = 3 A (this case) | ΔI = 4 A (`buck-48v-12v-20a-si`) |
|-------|----------------------|----------------------------------|
| HS conduction | 0.4993839 W | 0.4998443 W |
| HS switching | 7.5648 W | 7.5264 W |
| T_j,HS | 60.16046 °C | 60.06561 °C |
| LS conduction | 1.3570375 W | 1.3590553 W |
| T_j,LS | 43.39259 °C | 43.39764 °C |
| total | 9.4212213 W | 9.3852996 W |

Round trip (acceptance of #146): L = 11.25 µH gives ΔI = 4 A and must reproduce
`buck-48v-12v-20a-si` unchanged; that is a core unit test, not a separate case.

## Tolerance

As `buck-48v-12v-20a-si`: rel 1e-12 for ΔI and D (one division), 1e-9 for the switching loss
(linear arithmetic), 1e-6 for conduction, T_j and total (T_j fixed point of the core, stop
criterion 1e-6 K and below); abs 1e-12 W for the zero LS switching loss.

## Oracle

`oracle.py` computes ΔI from L and runs `buck_oracle.compute`; it also raises for an
inconsistent `i_ripple` (used by the companion case).
