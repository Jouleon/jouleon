# Insulated wire with convection (F6)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_thermal`, template
`insulated_round_wire`. Acceptance 2 of issue #182.

## Input

Wire r1 = 1.5 mm, λ1 = 390 W/(m·K), q = 5·10⁵ W/m³; insulation to r2 = 2.5 mm, λ2 = 0.25 W/(m·K);
convection h = 25 W/(m²·K) to T_amb = 30 °C on r = r2. Points r = 0, r1, r2 (on the x axis).

## Derivation

Q' = q·π·r1² = 3.5343 W/m flows radially through three resistances in series (Incropera &
DeWitt §3.3.1 cylindrical wall, §3.5.2 uniform generation):

T(r2) = T_amb + Q'/(2π·r2·h) = 39.0000 °C,
T(r1) = T(r2) + Q'/(2πλ2)·ln(r2/r1) = 40.1494 °C,
T(0) = T(r1) + q·r1²/(4λ1) = 40.1501 °C (= t_max).

Region means by quadrature of T(r): wire T(r1) + q·r1²/(8λ1) = 40.1497 °C; insulation
∫T·2πr dr/(π(r2² − r1²)) = 39.4785 °C. Heat through the convective surface = Q'.

## Tolerance

Temperatures abs 0.05 K = 0.5 % of the 10.15 K rise above ambient (issue #182: 0.5 %). Heat flows
rel 0.5 % (polygon area ≈ 1e-4).

Achieved (release, V12-VER-01): T(0) −1.59e-3 K, T(r1) −1.59e-3 K, T(r2) −5.0e-4 K, means
−1.6e-3 / −2.6e-4 K, Q' −1.0e-4 relative.

## Oracle

`oracle.py` evaluates the series-resistance closed form and cross-checks T(0) and T(r2) by
shooting the radial ODE (T, Φ) with solve_ivp through both layers to the Robin condition
(agreement < 1e-8 K).
