# Magnetics reference cases

Cases for the magnetics loss models beyond those in [`../losses/`](../losses/README.md): the
Steinmetz fit range for triangular flux, the DC-bias warning of the buck inductor and the
saturation warning against the material's B_sat(T) table.

## Steinmetz fit range for triangular flux (P6-CORE-01)

A Steinmetz fit (k, α, β) is measured with sinusoidal flux in a frequency range. For a
triangular or piecewise-linear flux the iGSE (Venkatachalam et al., IEEE COMPEL 2002,
eq. (11)) evaluates every linear segment j at the slope |ΔB_j|/Δt_j and the period's swing ΔB:

```text
p_seg,j = k_i · ΔB^(β−α) · (|ΔB_j|/Δt_j)^α
```

A symmetric triangle (D = 1/2) of the same swing ΔB and frequency f has the slope 2·f·ΔB and
the density `k_i·ΔB^β·(2f)^α`. The two are equal at the **equivalent frequency**

```text
f_eq,j = |ΔB_j| / (2 · ΔB · Δt_j)     → 1/(2·Δt_j) for a full-swing ramp
```

so the fit range must hold at f_eq,j (and at B̂ = ΔB/2), not at the fundamental. This is the
per-segment view of the composite waveform hypothesis (Sullivan, Harris, Herbert, APEC 2010)
and of Mühlethaler et al., IEEE TPEL 27(2), 2012. For a triangle of frequency f with rise
fraction D: `f_rise = f/(2D)`, `f_fall = f/(2(1−D))`.

For a general piecewise-linear flux the check groups the segments into ramps (monotonic runs
between turning points; reversals below 1e-3·ΔB and idle segments slower than 1 % of the
ramp's mean slope ignored) and uses ΔB_k and Δt_k of each ramp, so a sampled sine of
frequency f gives f_eq ≈ f. For the two-ramp triangles of these cases this is the formula above.

Note on the idle rule for curved ramps (physics review): the flux-weighted mean slope of a sine
half wave is (π/4)·B'_max, so segments with |cos θ| < 0.01·π/4 are dropped from Δt_k. That is
a fraction (2/π)·asin(0.01·π/4) ≈ 0.5 % of each half period once the sampling resolves it:
f_eq = f exactly at 64 samples per period, 1.0040·f at 1000 and 1.0050·f at 10⁵ (independent
re-implementation in Python). A sine within 0.5 % below f_max can therefore warn when it is
finely sampled.

The oracle ([`triangle_fit_oracle.py`](triangle_fit_oracle.py), standard library only) does not
use this formula: it finds f_eq by bisection on the loss equality above, and computes the core
loss from the two-segment closed form `P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α))`
(Venkatachalam 2002, eq. (13)).

Material in both cases: the values of the generic `example-ferrite` written out inline
(k = 1.5 W/m³, α = 1.4, β = 2.5; fit 20 … 500 kHz, B̂ 0.02 … 0.3 T; illustrative, no
datasheet), V_e = 3 cm³.

| Case | Input | f_eq (rise, fall) | Warnings |
|------|-------|-------------------|----------|
| `fit-range-triangle-symmetric` | f = 100 kHz, ΔB = 0.2 T, D = 0.5 | 100 kHz, 100 kHz | none |
| `fit-range-triangle-asymmetric` | f = 250 kHz, ΔB = 0.1 T, D = 0.2 | 625 kHz, 156.25 kHz | frequency 625 kHz > 500 kHz |

Tolerances: f_eq rel 1e-12 (one division in the tool; bisection converged to rounding in the
oracle), losses rel 1e-9 (closed-form powers and the Gamma function of k_i, as in
`losses/igse-triangle`).

## DC bias of the buck inductor (V1-CORE-01)

The Steinmetz / iGSE core loss is evaluated from the AC swing ΔB only; a DC flux B_dc is not
modelled. Steinmetz parameters are fitted with B_dc = 0, and under DC bias the loss density is
generally higher (Mühlethaler, Biela, Kolar, Ecklebe, "Core losses under the DC bias condition
based on Steinmetz parameters", IEEE TPEL 27(2), 2012). The model warns ("core loss ignores DC
bias") when |B_dc| > ΔB/2, i.e. when the flux B(t) is unipolar (engineering threshold
`DC_BIAS_RATIO_THRESHOLD = 1`, strict).

Flux linkage of a linear inductor: λ = L·i = N·A_e·B, so B(t) = L·i(t)/(N·A_e). For a CCM
buck (D = V_out/V_in, L = (V_in − V_out)·D/(ΔI·f_sw)):

```text
B_dc = L·I_out/(N·A_e)      ΔB = L·ΔI/(N·A_e)      |B_dc|/(ΔB/2) = 2·I_out/ΔI
```

so the warning appears at every CCM point away from the CCM/DCM boundary I_out = ΔI/2.

| Case | Input | B_dc, ΔB/2 | Warnings |
|------|-------|------------|----------|
| `dc-bias-buck-above` | 48 → 12 V, 20 A, ΔI = 4 A, 200 kHz, N = 10, A_e = 50 mm² (L = 11.25 µH) | 0.45 T, 0.045 T | DC bias |
| `dc-bias-buck-at-threshold` | same, I_out = 2 A = ΔI/2 | 0.045 T, 0.045 T | none (strict threshold, CCM boundary) |

Both have P_core = 0.0515881 W (iGSE triangle, independent of B_dc). Oracle:
[`dc_bias_oracle.py`](dc_bias_oracle.py) (standard library only; it also predicts the exact
warning list and asserts `expect_warnings`). Tolerance P_core rel 1e-9 as above.

## Saturation against B_sat(T) and structured warnings (#170, v2.12.0)

Every tool result that lists loss-model warnings as texts (`warnings`) also returns
`warning_details`: one object per loss-model warning, same order, with a `code` and the core's
raw values (keys carry the SI unit, e.g. `{"code": "flux_density_above_saturation",
"b_max_t", "b_sat_t"}`; `jouleon_io::loss_warning_json`). The cases below check those numbers
directly instead of through the rounded text.

Tool `magnetics_losses`, core block `material: example-ferrite`, V_e = 5 cm³, sine flux
f = 100 kHz, B̂ = 0.2 T plus a DC flux `b_dc`. Material values from the library table
(`crates/jouleon-library/src/magnetics.rs`, `example-ferrite`, generic example values, no
datasheet; checked there for this case): k = 1.5 W/m³, α = 1.4, β = 2.5; fit range
f 20 … 500 kHz, B̂ 0.02 … 0.3 T (no temperature bounds), so no fit-range warning;
B_sat = 0.49 T at 25 °C and 0.39 T at 100 °C, linear between, end value held outside.

```text
b_max = |b_dc| + B̂                                   (largest |B(t)| of the sine)
B_sat(T) = 0.49 T − 0.10 T·(T − 25 °C)/75 K          (25 °C ≤ T ≤ 100 °C)
warning when b_max > B_sat(t_core)                   (strict)
P_core = k·f^α·B̂^β·V_e = 1.5·10⁷·0.2^2.5·5·10⁻⁶ W = 3·√0.2 W = 1.3416408 W
```

The core loss of a sine is the original Steinmetz equation (iGSE identity,
`losses/steinmetz-ige-sine`) and does not contain b_dc, so all three cases have the same
P_core.

| Case | t_core, b_dc | b_max, B_sat | Warnings |
|------|--------------|--------------|----------|
| `saturation-ferrite-above` | 100 °C, 0.2 T | 0.4 T, 0.39 T (table end) | saturation, details 0.4 / 0.39 |
| `saturation-ferrite-below` | 100 °C, 0.18 T | 0.38 T, 0.39 T | none |
| `saturation-ferrite-interpolated` | 62.5 °C, 0.25 T | 0.45 T, 0.44 T (interpolated) | saturation, details 0.45 / 0.44 |

Oracle: [`saturation_oracle.py`](saturation_oracle.py) (standard library only; predicts the
exact warning list and asserts `expect_warnings`). Tolerances: b_max and B_sat rel 1e-12 (one
addition, one linear interpolation in the tool); P_core rel 1e-9 (closed-form powers, as in
`losses/steinmetz-ige-sine`).

`dc-bias-buck-above` also checks `warning_details` of the DC-bias warning (top level and
inductor): b_dc_t = B_dc = L·I_out/(N·A_e) = 0.45 T and delta_b_t = ΔB = L·ΔI/(N·A_e) = 0.09 T
(peak to peak), rel 1e-12.

## Magnetics designer (V20-CORE-02, issue #192; written in V20-VER-01, #201)

Active since V20-REF, run by the tool `magnetics_design` (project form):
`{"action": "evaluate", "project": <format-8 project with study.inductor.design>}` → `result`
= `MagneticDesignResult` as serialised by serde (`reluctance.{r_core, r_gap, fringing_factor,
l, a_l}`, `layout.{layers, turns_per_layer, porosity, r_dc_20, fill_outer, …}`, `b_peak`,
`b_dc`, `b_ac`, `b_sat`, `saturation_margin`, `p_v_core`, `p_core`, `p_winding`, `r_dc`,
`f_r_fundamental`, `t`, …; the JSON pointers start with `/result`), and
`{"action": "propose", "project", "target": DesignTarget, "max_candidates": 30}` →
`DesignProposal` (`smallest_turns`, `candidates[k].{turns, l_g, result}` sorted by total loss;
`max_candidates` above the 21 candidates so that `candidates/20` is returned). The expected
values were compared with the core through a scratch harness (not committed): all pass,
closed-form quantities to ≤ 2e-16, winding loss −2.4e-8, temperature −1.8e-6 K.

Oracle: [`design_oracle.py`](design_oracle.py) (module docstring lists every formula and
source). Points that make it independent of the code: McLyman's fringing factor and
temperature rise are evaluated in the handbook's own units (cm, cm², W/cm²), so the SI
coefficient 450·(10⁻⁴)^0.826 = 0.2235 of the code is checked, not reused; the toroid's A_e and
l_e come from the IEC 60205 constants of its dimensions, not from the library; the winding loss
sums the triangle series to n = 4000 with Dowell F_R(n·f, T) (the code: 64 harmonics plus the
Parseval tail at F_R(65·f); difference −1.9e-8 of p_winding, printed by the oracle).

| Id | Checks | Expected | Tolerance |
|----|--------|----------|-----------|
| `magnetics/design-ee-gapped-fringing` | `examples/projects/buck-inductor-design.jouleon` as stored: EE core A_e 83 mm², l_e 74 mm, h_w 20 mm; μ_r 2000; N = 10; l_g 1.33 mm, fringing on; round 1.0/1.1 mm; 20 A, ΔI 4 A, 200 kHz, D 0.25, 40 °C | F = 1 + (l_g/√A_e)·ln(2G/l_g) = 1.496894; L = μ0N²A_e/((l_e − l_g)/μ_r + l_g/F) = 11.2777 µH; B̂ = L·22 A/(N·A_e) = 0.29893 T; B_dc 0.27175 T; ΔB/2 0.027175 T; iGSE P_core 29.93 mW; 1 layer of 10 turns, η = 10·(√π/2)·d/h_w = 0.44311; P_cu 7.1343 W (F_R(f) = 3.345 at T); T = 130.413 °C (ΔT = 450·ψ^0.826, ψ in W/cm²); B_sat(T) = 0.39 T (table end value), margin 0.2335 | closed forms rel 1e-9; winding loss, F_R, R_dc, B_sat rel 1e-6 (truncation 1.9e-8, fixed point 1e-9·T); T abs 1e-4 K |
| `magnetics/design-ee-gapped-no-fringing` | same, fringing off | F = 1, L = 7.63362 µH, A_L, B̂ 0.20234 T, P_core | rel 1e-9 |
| `magnetics/design-toroid-ungapped` | example-toroid 27 × 14 × 11 mm, example-powder μ_r 60, N = 40, gap 0, 2 A, ΔI 0.5 A, 100 kHz | IEC 60205: C1 = 2π/(h·ln(r2/r1)), C2 = 2π(1/r1 − 1/r2)/(h²·ln³(r2/r1)), l_e = C1²/C2, A_e = C1/C2; L = μ0μ_rN²A_e/l_e = 138.712 µH; B̂ 0.11311 T; P_core | rel 1e-9 |
| `magnetics/design-buck-proposal` | proposal for the same project: L_target 11.25 µH, B̂ < 0.8·B_sat(T), fill ≤ 0.4, N ≤ 30, gapped | per N by hand: gap from L(l_g) = L_target (brentq with fringing); N = 9: B̂ = 0.331 T > 0.312 T → rejected; smallest N = 10 (l_g = 1.33446 mm, B̂ 0.29819 T, T 130.41 °C) is also the lowest-loss candidate; 21 candidates N = 10 … 30; closest B̂/(k·B_sat) to 1 over all N is 4.4 % (no decision hangs on rounding) | counts exact; closed forms rel 1e-9; winding/T as above |

Observations for the review (V20-VER-01): the proposal keeps N = 30 at 398 °C as feasible (no
temperature limit in `DesignTarget`; McLyman's model and the Steinmetz fit are far outside
their range there), and B_sat(T) is held at the 100 °C value above the table, which is not
conservative for ferrite (B_sat keeps falling towards the Curie temperature). The designer also
reports no DC-bias or fit-range warning although B_dc = 10·ΔB/2 here.

## Permeability roll-off (v2.10.0, #282)

`mu-bias-toroid-powder`: ungapped example-toroid, example-powder, N = 40, μ(H) = μ_i/(1 + (H/8000 A/m)²), 10 A ± 1 A. Closed forms: H = N·i/l_e, B(H) = μ0·μ_i·H_h·atan(H/H_h), incremental L(I_dc) = N²·A_e·μ0·μ(H_dc)/l_e, secant L = N·A_e·ΔB/ΔI, μ(Ĥ)/μ_i (rel 1e-6). The c ≠ 2 quadrature, gapped cores, c_T, the bias-loss factor and DCM core loss are verified in `crates/jouleon-core/tests/magnetics_core_material.rs`.
