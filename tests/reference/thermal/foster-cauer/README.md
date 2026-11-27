# Foster → Cauer conversion

Status **`pending`**: P1-CORE-07 implements the conversion in `jouleon-core`; no tool exposes
it yet. Proposed tool `foster_to_cauer` (name and fields are a proposal; the tool author may rename
them and update `case.json`, but not the values).

## Proposed tool interface

Input: `foster`, list of `{ "r_th": K/W, "tau": s }`; `times` (s).
Result: `r_th` (K/W, sum of the Cauer resistances), `cauer`, list of `{ "r_th": K/W, "c_th": J/K }`
**ordered from the junction**, and `z_th` (K/W), the step response of the Cauer ladder at `times`
(computed from the Cauer network, not copied from the Foster formula).

Cauer ladder convention: node k (k = 1 is the junction) has capacitance C_k to the thermal
reference; R_k connects node k to node k + 1; R_n connects the last node to the reference
(case at fixed temperature). Power enters node 1.

## Input

The network of `thermal/foster-step`: (R_i, τ_i) = (0.05 K/W, 0.1 ms), (0.15 K/W, 2 ms),
(0.30 K/W, 50 ms); same times.

## Derivation

Z(s) = Σ R_i/(1 + s·τ_i) = N(s)/D(s), deg N = 2, deg D = 3. The Cauer ladder has the input
admittance Y(s) = s·C_1 + 1/(R_1 + 1/(s·C_2 + 1/(R_2 + 1/(s·C_3 + 1/R_3)))). Expanding Y = D/N as a
continued fraction about s = ∞ (Cauer first form: alternately remove the pole of Y at ∞, giving
s·C_k, and the constant of 1/Y at ∞, giving R_k) yields the element values uniquely. For an RC
impedance with positive R_i, τ_i all element values are positive.

First step by hand: for s → ∞, Z(s) → (1/s)·Σ R_i/τ_i, so C_1 = 1/Σ(R_i/τ_i) =
1/(500 + 75 + 6) = 1/581 J/K. The full expansion done in exact rational arithmetic
(`thermal_oracle.foster_to_cauer_exact`, Python `fractions.Fraction`, no rounding at all) gives

| k | R_k in K/W (exact) | R_k | C_k in J/K (exact) | C_k |
|---|--------------------|-----|--------------------|-----|
| 1 | 48223/719660 | 0.0670080316 | 1/581 | 0.0017211704 |
| 2 | 134588796373143/848680858539020 | 0.1585858748 | 1294776289/109182939300 | 0.0118587785 |
| 3 | 1618008498/5896401485 | 0.2744060936 | 1390702018892408209/8277191869933917000 | 0.1680161631 |

Checks: Σ R_k = 0.5 K/W = Σ R_i exactly (R_th preserved, Z(0) = Σ R_i in both forms).
Z_th(t) of the ladder equals the Foster Z_th(t) (values of `thermal/foster-step`); `oracle.py`
verifies this independently with the matrix exponential of the Cauer state-space model
(agreement better than 1e-12 relative).

## Tolerances

rel 1e-9 for R_th, element values and Z_th(t > 0) (backlog P1-CORE-07); abs 1e-15 K/W for
Z_th(0). A float64 continued fraction of this 3-element network reproduces the exact element
values to about 2e-16 relative (checked with a NumPy polynomial implementation), so 1e-9 leaves
room for other algorithms (e.g. via the Foster poles, or a Lanczos/QR-based conversion).
Networks with more elements and wider τ spread become ill-conditioned; such cases need their own
tolerance reasoning.
