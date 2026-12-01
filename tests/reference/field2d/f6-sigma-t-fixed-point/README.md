# DC electro-thermal fixed point σ(T) of an insulated wire (F6 + DC)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_thermal`, template
`insulated_round_wire` with `current_rms`, `sigma_20` and `alpha` (fixed point of
`jouleon_fem2d::thermal::solve_electro_thermal` at f = 0). Acceptance 5 of issue #182.

## Input

Copper wire r1 = 1 mm, σ20 = 5.8·10⁷ S/m, α = 3.93·10⁻³ 1/K, λ1 = 390 W/(m·K); insulation to
r2 = 2 mm, λ2 = 0.2 W/(m·K); convection h = 10 W/(m²·K) to 25 °C; I = 30 A DC (RMS = DC);
fixed-point tolerance 1e-6 K.

## Derivation

DC: uniform current density, P'(T) = I²/(σ(T)·π·r1²) with σ(T) = σ20/(1 + α·(T − 20 °C)) and T
the area-mean wire temperature (the coupling variable of the solver, strategy §6.4 item 3).
The mean wire temperature for a uniform source Q' (Incropera §3.3, §3.5; mean of
q·(r1² − r²)/(4λ1) over the disk = Q'/(8πλ1)):

T̄ = T_amb + Q'·R'_th, R'_th = 1/(2π·r2·h) + ln(r2/r1)/(2πλ2) + 1/(8πλ1) = 8.5107 K·m/W.

With c = I²·R'_th/(σ20·π·r1²) the fixed point is linear in T̄:

T̄ = (T_amb + c·(1 − 20α))/(1 − c·α) = 76.336 °C (loop gain c·α = 0.165, no runaway),

σ = 4.7486·10⁷ S/m, R' = 1/(σπr1²) = 6.7032 mΩ/m, P' = I²R' = 6.0329 W/m (= source), centre
temperature T(0) = T_amb + P'·(1/(2πr2h) + ln(r2/r1)/(2πλ2) + 1/(4πλ1)) = 76.337 °C.

## Tolerance

Temperatures abs 0.25 K = 0.5 % of the 51.3 K rise (issue #182: 0.5 %); σ, R', P' rel 0.5 %.
Error budget: polygon area of the wire ≈ 1e-4 (enters R' directly), mesh error of the
temperatures O(h²) (< 1e-4 of the rise, see `f6-wire-insulation-convection`), fixed-point stop
1e-6 K.

Achieved (release, V12-VER-01): T̄ +4.2e-3 K, T(0) +4.2e-3 K, σ −1.4e-5, R' and P' +1.1e-4
relative (11 iterations).

## Oracle

`oracle.py` solves the linear fixed point in closed form and cross-checks it by plain
iteration (agreement 1e-10 K).
