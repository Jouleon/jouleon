# Mode-3 inductor losses from the simulated current (CCM)

Status **`pending`** until BETA-CORE-01 (#146, scope 4) and BETA-AI-01 (#149). Written test
first in BETA-VER-01 (#148).

## Proposed interface

`periodic_steady_state` (template `buck`) gains an optional `inductor` object with the keys of
the project file's `study.inductor` (format version 5, `crates/jouleon-io/SCHEMA.md`): `v_e`
(m³), `a_e` (m²), `turns`, `core` (`{type: "steinmetz", k, alpha, beta}` or `{type: "library",
material}`), `winding` (`r_dc_20` Ω, `alpha_t` 1/K, `ac_factor` none / table / dowell),
`thermal` (`r_th` K/W to `t_ambient`). Result: `inductor.{p_core_w, p_winding_w}` in W and
`inductor.t_winding_c` in °C, computed by the core from the **simulated** periodic inductor
current (spectrum → winding loss per harmonic) and the simulated flux (B(t) = ∫v_L dt/(N·A_e),
iGSE over the period), not from the operating-point shortcut.

## Input

The circuit of [`buck-mode1-vs-mode3`](../buck-mode1-vs-mode3/) (48 V, D = 0.25, 200 kHz,
L = 11.25 µH, two `example-si-100v`, C = 100 µF, 2 K/W, 40 °C, dt_max = 5 ns) with a **5 A**
current sink, so ΔI/2 = 2 A < 5 A (CCM) and the ripple carries 44 % of the winding loss.
Inductor: N = 10, A_e = 50 mm², V_e = 3 cm³; generic Steinmetz k = 1.5 W/m³, α = 1.4, β = 2.5
(values of `example-ferrite`, illustrative); R_dc,20 = 3 mΩ, α_T = 0.00393 1/K, Dowell m = 4,
h = 0.3 mm, η = 0.8, ρ20 = 1/58·10⁻⁶ Ω·m; R_th = 15 K/W to ambient.

## Derivation (analytic triangle model = expected values)

- ΔI = (V_in − V_out)·D/(L·f) = 36·0.25/(11.25 µH·200 kHz) = 4 A.
- ΔB = (V_in − V_out)·D/(f·N·A_e) = 9/(2·10⁵·10·5·10⁻⁵) = 0.09 T, rising for D·T.
- Core: iGSE triangle P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1 − D)^(1−α)) (Venkatachalam 2002, see
  `losses/igse-triangle`), P_core = P_v·V_e = **0.0515881 W**.
- Winding: P_w = R_dc(T)·(I² + Σ_n I_n,rms²·F_R(n·f, T)), I_n,rms = ΔI·|sin(πnD)|/(√2·π²n²D(1−D)),
  F_R Dowell with Δ = √η·h/δ(T) and ρ(T) in δ (as `losses/dowell-foil-hot`).
- T_L = T_a + R_th·(P_core + P_w(T_L)) → **T_L = 42.9638 °C**, P_w = **0.1459998 W**
  (DC part 0.0817686 W, ripple part 0.0642312 W).

## Tolerance

rel **1 %** for P_core and P_w (acceptance of #146), abs 0.03 K for T_L (1 % of the inductor
loss times R_th). Model differences of mode 3 against the triangle: R_DS(on) drops change the
volt-seconds by ~1e-4 (see `buck-mode1-vs-mode3`), the 25 mV output ripple changes v_L by
< 1e-3, and sampling at dt = 5 ns (1000 points per period) truncates the spectrum at harmonic
500: the oracle's FFT route changes P_w by 8e-6. So 1 % leaves room for the tool's waveform
resolution, while a missing ripple term (−44 %), F_R at the wrong frequency or ΔB from i_ripple
instead of the volt-seconds fail clearly.

Not a reference case: in DCM the simulated current differs visibly from the triangle model
(#146 acceptance, documented core test).

## Oracle

`oracle.py`: route 1 closed forms (n ≤ 20 000 harmonics, brentq for T_L) = case values; route 2
FFT of the sampled current at dt_max (what mode 3 does) must agree within 1e-3.
