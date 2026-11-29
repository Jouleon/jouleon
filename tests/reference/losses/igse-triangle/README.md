# iGSE of a triangular flux density (buck inductor ripple)

Status **`pending`** (written in P5-VER-02, #136; activated by P5-AI-06, #139). Tool
`magnetics_losses`, schema proposal in [`../README.md`](../README.md).

## Input

Example core material as in [`../steinmetz-ige-sine`](../steinmetz-ige-sine/README.md):
k = 3.0 W/m³, α = 1.45, β = 2.6, V_e = 5·10⁻⁶ m³.
B(t) piecewise linear (`flux.kind = "piecewise_linear"`): t = [0, 1.25, 5] µs,
B = [−0.05, +0.05, −0.05] T, i.e. f = 200 kHz, ΔB = 0.1 T peak to peak, rising during
D = 0.25 of the period (the inductor flux of a 48 V → 12 V buck).

## Derivation

Source: Venkatachalam et al., COMPEL 2002, piecewise-linear iGSE (eq. 11):
P_v = k_i·(ΔB)^(β−α)/T · Σ_m |ΔB_m/Δt_m|^α·Δt_m.

Two segments, ΔB_1 = ΔB over D·T and ΔB_2 = −ΔB over (1 − D)·T:

P_v = k_i·ΔB^(β−α)·f·[(ΔB/(D T))^α·D T + (ΔB/((1−D) T))^α·(1−D) T]
    = k_i·ΔB^β·f^α·(D^(1−α) + (1 − D)^(1−α)).

| Quantity | Value |
|----------|-------|
| k_i | 0.16709318681 (unit of k, as the sine case) |
| D^(1−α) + (1−D)^(1−α) | 1.866066 + 1.138210 = 3.004276 |
| P_v | 61 262.1275 W/m³ |
| P_core | 0.306310637 W |

For comparison the sine of the same peak (B̂ = 0.05 T, 200 kHz) gives P_v = 60 386 W/m³ by
Steinmetz; the triangle at D = 0.25 is 1.45 % higher. The iGSE ignores the DC bias of the
inductor flux (B here has zero mean; an offset would not change the result in this model).

## Tolerance

rel 1e-9: closed form per segment (acceptance criterion 1 of P5-CORE-01), floating point only.

## Oracle

`oracle.py` resamples each segment of the given B(t) points (4001 points) and sums
|ΔB/Δt|^α·Δt from finite differences (exact on a linear segment), with k_i from a quadrature,
then asserts the closed form above. Agreement: ≤ 1e-15 relative.
