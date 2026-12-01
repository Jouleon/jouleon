# Voltage step on a stranded coax loop (F5 field-circuit coupling)

Status **`active`**, **slow** (25 s in a debug build, 0.9 s in release; runs in the release
`jouleon check tests/reference` of CI and `scripts/check.sh`). V12-VER-01, issue #186. Tool
`field2d_transient`, template
`stranded_coax_loop`, mode `voltage_step`: the F5 field region (V12-FEM-02) is a
`CompanionDevice` port in `Circuit::transient_coupled` (V12-CORE-01) with a DC source and a
series resistor. Acceptance 1 of issue #181 through the tool path.

## Input

Coax a = 1.5 mm (inner conductor), b = 4 mm, c = 5 mm (return conductor b … c), both stranded
with N = 20 turns (uniform current density, no eddy currents), μ_r = 1, l_z = 0.2 m, winding
resistance R_s = 0.05 Ω; series resistor R = 0.15 Ω, source 5 V from t = 0. h = 0.5 µs,
t_stop = 1.26 ms (2520 steps ≈ 12τ). Samples at 50, 100, 200, 300, 500 µs.

## Derivation

Uniform current density in both conductors, Ampère's law and L' = 2W'/I² (Grover; same three
terms as `field2d/coax-l`):

L' = μ0/(8π) + μ0/(2π)·ln(b/a) + μ0/(2π)·[c⁴·ln(c/b)/(c² − b²)² − (3c² − b²)/(4(c² − b²))]
   = 2.62745·10⁻⁷ H/m (per turn²),

L = N²·l_z·L' = 21.020 µH, R_tot = R_s + R = 0.2 Ω, τ = L/R_tot = 105.10 µs,
I∞ = V/R_tot = 25 A, i(t) = I∞·(1 − e^(−t/τ)).

- samples: 9.4645, 15.3459, 21.2719, 23.5603, 24.7853 A,
- `i_final_a` = i(t_end) = 24.99984 A (t_end = 2520·h),
- `tau_63_s`: the tool takes the first crossing of 63.2 % of `i_final_a` (not of I∞):
  t* = −τ·ln(1 − (1 − e⁻¹)·i_end/I∞) = 105.097 µs,
- `v_end_v` = R_s·i_end + L·di/dt(t_end) = 1.250023 V (passive port voltage),
- `w_end_j` = ½·L·i_end² = 6.5686 mJ.

## Tolerance

Samples abs 0.25 A = 1 % of I∞, `tau_63_s` rel 1 % (issue #181: 1 %), `w_end_j` rel 1 %. Error
budget: backward Euler stretches τ to h/ln(1 + h/τ) ≈ τ·(1 + h/(2τ)) = +0.24 %, current error
at t = τ about h/(2τ)·e⁻¹·I∞ = 0.09 % of I∞; mesh error of L' (energy quantity, O(h²)) below
0.1 % on the template mesh (`field2d/coax-l` meets 0.5 % on a coarser mesh). `i_final_a` and
`v_end_v` rel 1e-4: at 12τ the remaining transient is e⁻¹² = 6e-6 and the end values are set by
the resistances only.

Achieved (release, 0.9 s, 18 708 triangles, V12-VER-01): samples −0.013 … −0.002 A (≤ 0.14 %),
τ_63 +0.18 %, i_final −1.3e-7, v_end +4.0e-7, W_end −0.06 % relative.

## Oracle

`oracle.py` computes L' by quadrature of μ0·H(r)²·2πr (asserting the three-term closed form to
1e-11) and the step response values above.
