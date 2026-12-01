# Heated cylinder with a fixed surface temperature (F6)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_thermal`, template `custom` (free
geometry model, V12-FEM-03) solved by the F6 heat conduction of V12-FEM-01. Acceptance 1 of
issue #182.

## Input

One circle, R = 4 mm, λ = 15 W/(m·K), uniform q = 2·10⁷ W/m³ (material `q`), boundary condition
`fixed_temperature` T_s = 60 °C on the circle, `max_element_size` 0.2 mm (4572 triangles).
Evaluation points r = 0 and r = R/2.

## Derivation

Steady radial conduction, −(1/r)·d/dr(r·λ·dT/dr) = q, regular at r = 0 and T(R) = T_s
(Incropera & DeWitt, *Fundamentals of Heat and Mass Transfer*, 6th ed., §3.5.2):

T(r) = T_s + q·(R² − r²)/(4λ).

- T(0) = 60 + 2e7·1.6e-5/60 = 65.3333 °C, T(R/2) = 64.0000 °C (rise 5.333 K at the centre),
- area mean T̄ = T_s + q·R²/(8λ) = 62.6667 °C,
- heat leaving through the surface = Q' = q·π·R² = 1005.31 W/m (= the source ∫q dA),
- energy balance error 0.

## Tolerance

Temperatures: abs 0.027 K = 0.5 % of the 5.33 K rise (issue #182 asks 0.5 %; stated on the rise,
not on the °C value, which would allow 6 % of the rise). Discretisation estimate: P1 nodal error
and the interpolation error between nodes, h²/8·|T''| = (0.2 mm)²/8·q/(2λ) = 3.3e-3 K. Heat and
source: rel 0.5 %; the inscribed polygon of the circle loses (2π/n)²/6 ≈ 1e-4 of the area.
Energy balance: abs 1e-3 W/m (1e-6 of Q', solver residual).

Achieved (release, V12-VER-01): T(0) +1.07e-3 K, T(R/2) −1.30e-3 K, mean −1.24e-3 K, Q' −1.0e-4
relative, balance 1e-11 W/m.

## Oracle

`oracle.py` evaluates the closed form and checks the mean by quadrature and Q' by Fourier's law
at the surface.
