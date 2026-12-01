# Magnetics loss cases (phase 5: inductors and transformers)

Reference cases for the magnetics loss models of P5-CORE-01 (#135) and their coupling to the
FEM R_ac(f) sweep of P5-FEM-09 (#137), written test first in P5-VER-02 (#136). All are
`active` since the tools exist (P5-AI-06, #139; differences of the final schema in
[Final schema](#final-schema-p5-ai-06) below). The tool names and input schemas below were the
**proposals** and the contract for that task. It may rename fields (and then updates `input` and
the JSON pointers of the cases), but never the physical inputs, the expected values or the
tolerances without a written reason.

All values in SI units (W, W/m³, T, Hz, s, m, m³, Ω, Ω·m, A), temperatures in °C, temperature
coefficients in 1/K. Oracles: `oracle.py` per case, shared models in
[`magnetics_oracle.py`](magnetics_oracle.py) (NumPy/SciPy, no Jouleon).

| Id | Tool | Checks | Tolerance |
|----|------|--------|-----------|
| `losses/steinmetz-ige-sine` | `magnetics_losses` | iGSE with sine B = Steinmetz k·f^α·B̂^β; k_i | rel 1e-9 |
| `losses/igse-triangle` | `magnetics_losses` | piecewise-linear iGSE, triangle with D = 0.25 | rel 1e-9 |
| `losses/dowell-foil` | `magnetics_losses` | Dowell F_R(f), m = 4 foil layers, Δ = 1e-3 … 3 | rel 1e-8 |
| `losses/copper-tc` | `magnetics_losses` | R(T) = R20·(1 + 0.00393·(T − 20 °C)), library copper (IEC 60028) | rel 1e-9 |
| `losses/winding-harmonic-triangle` | `magnetics_losses` | harmonic copper loss of a buck triangle current, F_R ∝ √f above a corner | remainder bound of 32 harmonics (abs 3e-6 W) |
| `field2d/round-wire-copper-loss` | `field2d_rac_sweep` | FEM R_ac(f) of a round wire at 12 harmonics → harmonic copper loss | rel 1 % (FEM eddy current) |

The last case lives in [`../field2d/round-wire-copper-loss`](../field2d/round-wire-copper-loss/)
because it runs the FEM; it uses the `winding` result block defined here.

Generic example core material in all core-loss cases: **k = 3.0 W/m³ (f in Hz, B in T),
α = 1.45, β = 2.6**, V_e = 5·10⁻⁶ m³. These are invented, ferrite-like numbers
(P_v = 134 kW/m³ at 100 kHz, 0.1 T), not the data of any real material.

## Conventions the cases rely on

- **Steinmetz units.** P_v = k·f^α·B̂^β in W/m³ with f in Hz and B̂ (peak, not peak to peak) in
  T. The value of k depends on this choice of units; a table in mW/cm³ with f in kHz and B in mT
  must be converted at the edge (rule 4 of AGENTS.md).
- **iGSE** (Venkatachalam et al. 2002): P_v = (1/T)∫₀ᵀ k_i·|dB/dt|^α·(ΔB)^(β−α) dt with ΔB the
  peak-to-peak flux density of the period (one major loop, no minor loops, no DC-bias or
  relaxation correction) and k_i = k / ((2π)^(α−1)·∫₀^{2π}|cos θ|^α·2^(β−α) dθ), unit as k.
- **RMS, not peak, in the harmonic sum.** P_cu = I_dc²·R_dc + Σ_n I_n,rms²·R_dc·F_R(n·f);
  I_n,rms = Î_n/√2.
- **F_R = R_ac/R_dc** at the same temperature. R_dc(T) = R_dc,20·(1 + α20·(T − 20 °C)).
- **Dowell** with Δ = √η·h/δ, δ = √(ρ(T)/(π·f·μ0·μ_r)), μ0 = 1.25663706212e-6 H/m (CODATA 2018,
  as the field2d cases). The cases run at 20 °C so they do not depend on whether ρ(T) or ρ20
  enters δ (see open question 2 below).

## Proposed tool `magnetics_losses`

Core loss and winding loss of one inductor (or one transformer winding) at a given waveform.
`core` and `winding` are both optional; at least one is required. Each present block gives the
matching result block.

| Input field | Unit | Meaning |
|-------------|------|---------|
| `core.steinmetz.{k, alpha, beta}` | W/m³, –, – | Steinmetz parameters, P_v = k·f^α·B̂^β with f in Hz, B̂ in T |
| `core.v_e` | m³ | effective core volume, P_core = P_v·V_e |
| `core.flux` | – | `{"kind": "sine", "f": Hz, "b_peak": T}` (shortcut), or `{"kind": "piecewise_linear", "t": [s], "b": [T]}`: one period, `t` strictly increasing, period = t[last] − t[0], `b[last] = b[0]` |
| `winding.r_dc_20` | Ω | DC resistance of the winding at 20 °C |
| `winding.conductor` | – | `"copper"` (library data: IEC 60028, ρ20 = 1/58·10⁻⁶ Ω·m, α20 = 0.00393 1/K) or `{"rho_20": Ω·m, "alpha_20": 1/K}` |
| `winding.t_winding` | °C | winding temperature (later alternative: `thermal: {t_ambient °C, r_th K/W}` with the fixed point of P5-CORE-01) |
| `winding.f_r` (optional, absent = F_R ≡ 1) | – | `{"kind": "table", "f": [Hz], "factor": [–]}` (monotone, log-f interpolation, clamped outside with a warning; the shape `field2d_rac_sweep` returns as `f_r_table`), or `{"kind": "dowell", "layers": m, "thickness": h in m (foil, or equivalent layer thickness), "porosity": η (–, default 1)}` |
| `winding.current` (optional) | – | `{"kind": "dc", "i": A}`, `{"kind": "sine", "f": Hz, "i_rms": A}`, `{"kind": "harmonics", "i_dc": A, "f": [Hz], "i_rms": [A]}`, or `{"kind": "triangle", "i_dc": A, "delta_i": A (peak to peak), "duty": D (rise fraction), "f": Hz, "harmonics": N}` (buck inductor ripple, closed-form Fourier coefficients up to harmonic N) |
| `winding.report_frequencies` (optional) | Hz | frequencies at which F_R and R_ac are reported |

Result:

- `core.k_i` (unit of k), `core.p_v_w_per_m3` (W/m³), `core.p_core_w` (W);
- `winding.rho_ohm_m` (Ω·m, at `t_winding`), `winding.r_dc_ohm` (Ω, at `t_winding`);
- with a current: `winding.i_rms_a` (A, from the spectrum), `winding.p_dc_w` = I_dc²·R_dc,
  `winding.p_ac_w` = Σ_n I_n,rms²·R_dc·F_R(f_n), `winding.p_winding_w` = sum (W),
  `winding.remainder_bound_w` (W, bound of the truncated harmonics, triangle only),
  `winding.harmonics[k]`: `{n, f_hz, i_rms_a, f_r, p_w}` for k = 0 … N − 1 (harmonic n = k + 1);
- with `report_frequencies`: `winding.r_ac[k]`: `{f_hz, f_r, r_ac_ohm}`;
- `total_w` = `p_core_w` + `p_winding_w` (W), `warnings` (list of strings, e.g. table clamped).

## Proposed tool `field2d_rac_sweep`

R_ac(f) table of a field2d template (P5-FEM-09 `rac_sweep`), in the shape `magnetics_losses`
takes as `winding.f_r`. Optionally the harmonic copper loss of a current through it, computed by
the same core function as `magnetics_losses` (the tool only passes the FEM table on; no loss
arithmetic in `jouleon-ai`).

| Input field | Unit | Meaning |
|-------------|------|---------|
| `template`, `geometry`, `materials`, `fineness`, `refinement` | – | as `field2d_extract_rl` (f > 0 templates: `round_wire`, `tube`, `slot_conductor`, `two_wire`, later the foil winding of P5-FEM-09) |
| `frequencies` | Hz | sweep points, all > 0; R_dc comes from the static (f = 0) solve, always done |
| `length` (optional, with `current`) | m | conductor length, R = R'·length |
| `current` (optional) | – | as `winding.current` of `magnetics_losses` |

Result: `r_dc_ohm_per_m` (Ω/m); `points[k]`: `{f_hz, r_ohm_per_m, l_h_per_m, f_r}` per sweep
frequency (F_R = R'(f)/R'_dc); `f_r_table`: `{"kind": "table", "f": [Hz], "factor": [–]}`;
with `current`: `winding` as in `magnetics_losses` (p_dc_w, p_ac_w, p_winding_w, …, in W).

## Open questions for P5-CORE-01 / P5-AI-06

1. **One tool or two for the coupling.** If `field2d_rac_sweep` should not take a `current`,
   `field2d/round-wire-copper-loss` keeps its `/points/*` and `/r_dc_ohm_per_m` checks, and the
   `/winding/*` checks move to a `magnetics_losses` case whose F_R table is the sweep result.
2. **ρ(T) in δ.** Physically the skin depth grows with ρ(T) (Δ ∝ 1/√ρ(T)); a case at
   T ≠ 20 °C (`losses/dowell-foil-hot`) follows once P5-CORE-01 states its choice.
3. **Table interpolation.** "log-f interpolation" may mean F_R linear in ln f or ln F_R linear
   in ln f. The cases put table points exactly on every harmonic used, so they hold for both.

## Final schema (P5-AI-06)

The tools implement the proposals above, with these differences (no case input or expected
value depends on them except where noted):

- `winding.current.kind = "harmonics"` mirrors the core spectrum: `{f_0 (Hz), i_dc (A),
  i_rms: [A] (harmonic k at k·f_0), tail_rms_sq (A², optional)}` instead of a free list of
  frequencies.
- `winding.current.kind = "triangle"` charges the Parseval tail of the harmonics above N
  (`ΔI²/12 − Σ_{k≤N} I_k,rms²`, from the core) at F_R((N+1)·f) unless `tail: false`. With an F_R
  table that ends at N·f this is clamped and reported in `warnings` (expected in
  `losses/winding-harmonic-triangle`, inside its remainder tolerance).
  `field2d/round-wire-copper-loss` defines its expected value as the 12-harmonic sum and
  therefore sets `tail: false`.
- Instead of `winding.remainder_bound_w` the result carries `winding.remainder_bound_a2` (core
  bound of the truncated ripple mean square, A²) and `winding.tail_rms_sq_a2`.
- `core.flux.kind = "triangle"` `{f, delta_b, duty}` is an additional shortcut; `conductor`
  `{rho_20, alpha_20}` needs `rho_20` only for `f_r.kind = "dowell"` and `rho_ohm_m`.
- Answers to the open questions: one tool (`field2d_rac_sweep` takes `current`); ρ(T) enters δ in
  Dowell; the table is linear in F_R over ln f (P5-CORE-01).

## Steinmetz fit-range warning (BETA-CORE-01)

Cases `losses/steinmetz-fit-range-inside`, `-b-outside`, `-f-outside` (BETA-VER-01, #148),
`active` since #149. A Steinmetz fit is only valid inside the frequency and flux-density
range of the loss curves it was fitted to; outside it Jouleon returns the extrapolated value
and a warning (#146 scope 3), never a silent extrapolation or an error.

Proposed input (additive to `core`):

| Field | Unit | Meaning |
|-------|------|---------|
| `core.material` | – | library id (e.g. `example-ferrite`), alternative to `core.steinmetz`; brings Steinmetz values and fit range |
| `core.fit_range` (optional) | Hz, T | `{f_min, f_max, b_peak_min, b_peak_max}` with inline `steinmetz`; absent = no range check |

Result: `warnings` (list of strings) gets one entry per violated range that contains the
words `fit range` (e.g. "core: B_peak = 0.35 T outside the Steinmetz fit range 0.02 … 0.3 T").
The temperature of the fit (`SteinmetzFitRange::t_core`) is a single value, not a range; how it
enters a warning is left to #146 and not checked here.

Proposed case key `expect_warnings` (runner extension for #149, like `expect_error`): a list of
substrings; the case passes only if every substring occurs in some entry of the result's
`/warnings`, and an empty list requires `/warnings` to be empty (or absent). The numeric
`expected` values are checked as usual.

## Dowell F_R at Δ = 1, m = 1 … 5 (issue #192 acceptance 2; V20-VER-01)

`losses/dowell-delta1-m1` … `-m5`, **active** (tool `magnetics_losses`). Copper foil,
h = 0.2 mm, porosity 1, 20 °C, ρ20 = 1/58·10⁻⁶ Ω·m; report frequencies 109 182.31 Hz (Δ = h/δ =
1 with μ0 = 1.25663706212e-6 H/m) and 272.956 Hz (Δ = 0.05).

| m | F_R(Δ = 1) | 1 + (5m² − 1)/45·Δ⁴ at Δ = 0.05 |
|---|------------|----------------------------------|
| 1 | 1.0856357047503 | 1.00000055556 |
| 2 | 1.4060090766533 | 1.00000263889 |
| 3 | 1.9399646964915 | 1.00000611111 |
| 4 | 2.6875025642651 | 1.00001097222 |
| 5 | 3.6486226799739 | 1.00001722222 |

Δ = 1: Dowell 1966 eq. (16) in its complex form, a = (1 + j)Δ, F_R = Re(a·coth a) +
(m² − 1)/3·Re(2a·tanh(a/2)), evaluated with NumPy complex arithmetic; the real φ1/φ2 form and the
1D diffusion solve (`magnetics_oracle.dowell_ode`) agree to 1e-10 / 1e-9 (oracle
[`dowell_delta1_oracle.py`](dowell_delta1_oracle.py)). Tolerance rel 1e-8: rounding plus the μ0
choice (4π·10⁻⁷ vs. CODATA moves Δ by 2.7e-10). Δ = 0.05: the low-Δ series; its distance to the
exact form is below 1e-11 (asserted; the O(Δ⁸) term is ~1e-12), tolerance abs 1e-10.
