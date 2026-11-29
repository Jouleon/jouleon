# iGSE with sinusoidal flux density equals Steinmetz

Status **`pending`** (written in P5-VER-02, #136; activated by P5-AI-06, #139). Tool
`magnetics_losses`, schema proposal in [`../README.md`](../README.md).

## Input

Generic example core material (invented ferrite-like values, see `../README.md`):
k = 3.0 W/m³ (f in Hz, B in T), α = 1.45, β = 2.6; V_e = 5·10⁻⁶ m³.
B(t) = B̂·sin(2πft), B̂ = 0.1 T, f = 100 kHz (`flux.kind = "sine"`).

## Derivation

Source: K. Venkatachalam, C. R. Sullivan, T. Abdallah, H. Tacca, "Accurate prediction of
ferrite core loss with nonsinusoidal waveforms using only Steinmetz parameters", IEEE Workshop
on Computers in Power Electronics (COMPEL), 2002, eqs. (7)–(9).

iGSE: P_v = (1/T)∫₀ᵀ k_i·|dB/dt|^α·(ΔB)^(β−α) dt, with
k_i = k / ((2π)^(α−1)·∫₀^{2π}|cos θ|^α·2^(β−α) dθ).

For B = B̂ sin θ, θ = 2πft: |dB/dt| = 2πf·B̂·|cos θ|, ΔB = 2B̂, dt = dθ/(2πf). Then
(1/T)∫|dB/dt|^α dt = (2πf B̂)^α/(2π)·∫₀^{2π}|cos θ|^α dθ, and

P_v = k_i·(2B̂)^(β−α)·(2π)^(α−1)·f^α·B̂^α·∫|cos θ|^α dθ = k·f^α·B̂^β,

i.e. k_i is defined so that the iGSE reproduces the Steinmetz equation for sine B exactly. With
∫₀^{2π}|cos θ|^α dθ = 2√π·Γ((α+1)/2)/Γ(α/2 + 1) = 3.538320 for α = 1.45:

| Quantity | Value |
|----------|-------|
| k_i | 0.16709318681 (unit of k) |
| P_v = 3.0·(10⁵)^1.45·0.1^2.6 | 134 005.0776 W/m³ |
| P_core = P_v·V_e | 0.670025388 W |

β ≠ α and both non-integer, so mixing up B̂ and ΔB (factor 2^β or 2^(β−α)), dropping the
2^(β−α) or (2π)^(α−1) factors, or using peak-to-peak B in the shortcut fails the case.

## Tolerance

rel 1e-9 (closed form; the only non-elementary part is the |cos θ|^α integral, which the core
evaluates by the Gamma form or by quadrature; both reach ≤ 1e-12). This is acceptance
criterion 1 of P5-CORE-01.

## Oracle

`oracle.py` integrates the iGSE integrand of the actual waveform over one period with
`scipy.integrate.quad` (breaks at the zeros of dB/dt) and k_i from a quadrature of |cos θ|^α
(asserted against the Gamma form to 1e-12), then asserts the Steinmetz closed form. Agreement:
≤ 1e-15 relative.
