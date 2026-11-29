# Copper temperature coefficient of the winding resistance

Status **`pending`** (written in P5-VER-02, #136; activated by P5-AI-06, #139). Tool
`magnetics_losses`, schema proposal in [`../README.md`](../README.md).

## Input

Winding R_dc,20 = 50 mΩ, `conductor: "copper"` (library data, not given in the input, so the
case checks the library values), T_winding = 120 °C, 10 A DC, no F_R (≡ 1).

## Derivation

Source: IEC 60028:1925, *International standard of resistance for copper*: annealed copper at
20 °C has the volume resistivity 1/58 Ω·mm²/m = 1.72414·10⁻⁸ Ω·m and the constant-mass
temperature coefficient α20 = 0.00393 1/K (equivalently an inferred zero-resistance temperature
of −234.45 °C; IEC 60287 rounds it to 234.5).

R(T) = R20·(1 + α20·(T − 20 °C)) = 0.05·(1 + 0.00393·100) = 0.05·1.393 = 0.06965 Ω,
ρ(T) = ρ20·1.393 = 2.40172·10⁻⁸ Ω·m,
P = I²·R = 100·0.06965 = 6.965 W, P_ac = 0 (DC current).

The case checks the linear model of the core; how well a linear law fits measured copper
resistivity far from 20 °C is a model-accuracy question outside this case.

## Tolerance

rel 1e-9 (abs 1e-12 W for the zero AC loss): closed-form arithmetic.

## Oracle

`oracle.py` uses the inferred-zero form R(T)/R20 = (T0 + T)/(T0 + 20 °C), T0 = 1/α20 − 20 °C,
and P from a quadrature of R·i² over one second of the DC current, then asserts the linear form.
Agreement: exact to rounding (≤ 1e-16).
