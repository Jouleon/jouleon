# Dowell factor of a foil winding at 100 °C

Status **`active`** (BETA-VER-01, #148). Tool `magnetics_losses` (`winding.f_r.kind = "dowell"`,
`report_frequencies`). Answers open question 2 of [`../README.md`](../README.md): ρ(T) enters
the skin depth (P5-CORE-01 choice, `WindingResistance::f_r` passes `rho_20·(1 + α_T·(T − 20))`).

## Input

The winding of [`../dowell-foil`](../dowell-foil/): copper foil, m = 4 layers, h = 0.2 mm,
porosity η = 1, R_dc,20 = 20 mΩ, ρ20 = 1/58·10⁻⁶ Ω·m, α20 = 0.00393 1/K (IEC 60028), μ_r = 1,
μ0 = 1.25663706212e-6 H/m. Winding temperature **100 °C**. Report frequencies 1 kHz, 10 kHz,
100 kHz, 300 kHz, 1 MHz.

## Derivation

ρ(100 °C) = ρ20·(1 + 0.00393·80) = 1.3144·ρ20 = 2.26621·10⁻⁸ Ω·m; R_dc(100 °C) = 26.288 mΩ.

The 1D diffusion equation of each layer, H'' = jωμ0σ(T)·H, is Dowell's (see
[`../dowell-foil/README.md`](../dowell-foil/README.md)) with σ = 1/ρ(T). So

F_R(f, T) = φ1(Δ) + (2/3)·(m² − 1)·φ2(Δ), Δ = h/δ(T), δ(T) = √(ρ(T)/(π·f·μ0)),

i.e. Δ(100 °C) = Δ(20 °C)/√1.3144 = 0.87224·Δ(20 °C). F_R is the ratio to R_dc *at the same
temperature*; R_ac = F_R·R_dc(T).

| f | Δ (100 °C) | F_R (100 °C) | F_R with ρ20 in δ (wrong) | R_ac (100 °C) |
|---|------------|--------------|---------------------------|---------------|
| 1 kHz | 0.08348 | 1.000085242 | 1.000147268 (+0.006 %) | 26.290 mΩ |
| 10 kHz | 0.2640 | 1.008522555 | 1.014721872 (+0.61 %) | 26.512 mΩ |
| 100 kHz | 0.8348 | 1.836045765 | 2.424490071 (+32 %) | 48.266 mΩ |
| 300 kHz | 1.446 | 7.524625942 | 11.17127744 (+48 %) | 197.807 mΩ |
| 1 MHz | 2.640 | 30.41732032 | 35.98937407 (+18 %) | 799.611 mΩ |

Low-Δ check: 1 + (5m² − 1)/45·Δ⁴ = 1 + 1.7556·0.08348⁴ = 1.0000852 at 1 kHz.

Physically the hot winding has a *lower* F_R (thicker skin depth) but a higher R_dc; at
100 kHz the AC resistance is almost unchanged (48.27 mΩ hot vs. 48.49 mΩ cold), a known
property of strongly skin-limited conductors (R_ac ∝ √ρ for Δ ≫ 1).

## Tolerance

rel 1e-8 for F_R and R_ac, as `losses/dowell-foil` (μ0 choice: 4π·10⁻⁷ vs. CODATA changes F_R
by ≤ 1.1e-9). rel 1e-12 for ρ(100 °C) and R_dc(100 °C) (two multiplications). Every modelling
error the case targets (ρ20 instead of ρ(T) in δ, F_R not normalised to R_dc(T), T in K) moves
a value by ≥ 0.6 %.

## Oracle

`oracle.py` solves the per-layer 1D diffusion ODE (DOP853, rtol 1e-12) with σ = 1/ρ(100 °C),
asserts the closed form (≤ 1e-10) and prints the ρ20 values of the table for comparison.
Agreement with the case: ≤ 3e-12 relative.
