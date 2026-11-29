# Dowell factor of a foil winding

Status **`pending`** (written in P5-VER-02, #136; activated by P5-AI-06, #139). Tool
`magnetics_losses` (`winding.f_r.kind = "dowell"`, `report_frequencies`), schema proposal in
[`../README.md`](../README.md).

## Input

Copper foil winding, m = 4 layers, foil thickness h = 0.2 mm, foil width = window height
(porosity η = 1, so the 1D field assumption of Dowell holds), R_dc,20 = 20 mΩ, T = 20 °C,
ρ20 = 1/58·10⁻⁶ Ω·m (given explicitly), μ_r = 1, μ0 = 1.25663706212e-6 H/m (CODATA 2018).
Report frequencies 0.1 Hz, 1 kHz, 10 kHz, 100 kHz, 300 kHz, 1 MHz.

## Derivation

Source: P. L. Dowell, "Effects of eddy currents in transformer windings", Proc. IEE 113(8),
1966, pp. 1387–1394.

In layer p (counted from the zero-field side) the 1D field H(x) obeys H'' = jωμ0σ·H with
H = (p − 1)·H1 and p·H1 on its two faces (Ampère, H1 = I/b_w). Solving and summing the layer
losses relative to the DC loss gives

F_R = R_ac/R_dc = φ1(Δ) + (2/3)·(m² − 1)·φ2(Δ),
φ1 = Δ·(sinh 2Δ + sin 2Δ)/(cosh 2Δ − cos 2Δ), φ2 = Δ·(sinh Δ − sin Δ)/(cosh Δ + cos Δ),
Δ = √η·h/δ, δ = √(ρ/(π·f·μ0)).

Low-Δ limit: φ1 = 1 + 4Δ⁴/45 + O(Δ⁸), φ2 = Δ⁴/6 + O(Δ⁸), so F_R = 1 + (5m² − 1)/45·Δ⁴.

| f | δ | Δ | F_R (Dowell) | 1 + (5m² − 1)Δ⁴/45 |
|---|---|---|--------------|---------------------|
| 0.1 Hz | 209 mm | 9.570e-4 | 1.0000000000015 | same |
| 1 kHz | 2.0898 mm | 0.09570 | 1.000147268 | 1.000147 |
| 10 kHz | 0.66085 mm | 0.3026 | 1.014721872 | 1.01473 |
| 100 kHz | 0.20898 mm | 0.9570 | 2.424490071 | 2.47 |
| 300 kHz | 0.12066 mm | 1.658 | 11.17127744 | 14.3 |
| 1 MHz | 0.066085 mm | 3.026 | 35.98937407 | 148 |

R_ac = F_R·R_dc: 48.490 mΩ at 100 kHz, 719.787 mΩ at 1 MHz.

The 0.1 Hz point is acceptance criterion 2 of P5-CORE-01 (F_R → 1 at Δ = 1e-3). There the
closed form cancels (cosh 2Δ − cos 2Δ ≈ 4Δ²): evaluated naively in double precision it gives
F_R − 1 = 1.06e-11 instead of 1.47e-12. That is far inside the tolerance, but an
implementation should switch to the series below Δ ≈ 1e-2 if it wants F_R − 1 itself.

## Tolerance

rel 1e-8. Closed form, but the value depends on μ0: with 4π·10⁻⁷ instead of the CODATA value
(rel 5.5e-10) Δ moves by 2.7e-10 and F_R by up to 4× that (d ln F_R/d ln Δ ≤ 4), ~1.1e-9, so
1e-9 would reject an otherwise correct implementation that uses the other μ0. 1e-8 still
catches every modelling error (m instead of m², missing 2/3, h/δ vs. h/(2δ), …), which change
F_R by percent.

## Oracle

`oracle.py` solves the 1D diffusion equation of each layer numerically (shooting with DOP853,
rtol 1e-12, loss from ∫|H'|²dx carried as an extra state) and sums the layer losses; no
hyperbolic functions. It asserts the Dowell closed form (≤ 1e-10); for Δ < 0.01 it uses the
Δ⁴ series (error < 1e-23) instead of the ODE, whose relative accuracy on the 1e-12 AC part is
too low. Agreement with the case: ≤ 3.3e-12 relative.
