# Round-wire R_ac(f) sweep coupled into the harmonic copper loss (F3 planar → loss model)

Status **`pending`**, **slow** (written in P5-VER-02, #136; activated by P5-AI-06, #139, after
P5-FEM-09 `rac_sweep`). Tool `field2d_rac_sweep`, schema proposal in
[`../../losses/README.md`](../../losses/README.md#proposed-tool-field2d_rac_sweep). This is the
end-to-end check of the FEM → loss coupling of phase 5: the FEM gives F_R(f), the core's
harmonic copper loss (the same function `magnetics_losses` uses) turns it into watts.

## Proposed tool interface

`field2d_rac_sweep`, `template: "round_wire"` as in [`../round-wire-skin`](../round-wire-skin/)
(`geometry.radius` a, `geometry.r_return` b: coaxial return, A = 0 on r = b; `materials.sigma`,
`mu_r`), `frequencies` (Hz, the sweep points; the static R'_dc solve is always done),
`length` (m), `current` (as `magnetics_losses`: `triangle` with `i_dc`, `delta_i`, `duty`, `f`,
`harmonics`). Result: `r_dc_ohm_per_m`, `points[k].{f_hz, r_ohm_per_m, l_h_per_m, f_r}`,
`f_r_table`, and `winding.{p_dc_w, p_ac_w, p_winding_w}` (W).

## Input

Copper round wire a = 0.5 mm, σ = 5.8·10⁷ S/m, μ_r = 1, return at b = 5 mm (b/a = 10 as in
`round-wire-skin`; b does not affect R'). Sweep at the N = 12 harmonics of 100 kHz,
f_n = n·100 kHz (δ = 0.209 … 0.0603 mm, a/δ = 2.39 … 8.29, inside the 1 % FEM range up to
a/δ ≈ 10). Current: buck triangle I_dc = 2 A, ΔI = 4 A peak to peak, D = 0.25, f = 100 kHz,
12 harmonics, conductor length 1 m.

## Derivation

R'(f) = Re Z'_int(f) with Z'_int = k·J0(ka)/(2π·a·σ·J1(ka)), k = (1 − j)/δ (Bessel solution,
derivation in [`../round-wire-skin/README.md`](../round-wire-skin/README.md)),
R'_dc = 1/(σπa²) = 21.952406 mΩ/m.

Harmonic RMS currents of the triangle (derivation in
[`../../losses/winding-harmonic-triangle/README.md`](../../losses/winding-harmonic-triangle/README.md)):
I_n,rms = ΔI·|sin(πnD)|/(π²n²D(1 − D)·√2).

P = I_dc²·R'_dc·l + Σ_{n=1}^{12} I_n,rms²·R'(n·f)·l.

| n | f | a/δ | I_n,rms (A) | R' (Ω/m) | F_R | P_n (mW) |
|---|---|-----|-------------|----------|-----|----------|
| 1 | 100 kHz | 2.393 | 1.080759 | 3.182662e-2 | 1.44980 | 37.17478 |
| 2 | 200 kHz | 3.384 | 0.382106 | 4.315781e-2 | 1.96597 | 6.30126 |
| 3 | 300 kHz | 4.144 | 0.120084 | 5.147696e-2 | 2.34493 | 0.74231 |
| 4 | 400 kHz | 4.785 | 0 | 5.842924e-2 | 2.66163 | 0 |
| 5 | 500 kHz | 5.350 | 0.043230 | 6.458059e-2 | 2.94185 | 0.12069 |
| 6 | 600 kHz | 5.861 | 0.042456 | 7.015549e-2 | 3.19580 | 0.12646 |
| 7 | 700 kHz | 6.330 | 0.022056 | 7.528669e-2 | 3.42954 | 0.03663 |
| 8 | 800 kHz | 6.767 | 0 | 8.006481e-2 | 3.64720 | 0 |
| 9 | 900 kHz | 7.178 | 0.013343 | 8.455417e-2 | 3.85170 | 0.01505 |
| 10 | 1 MHz | 7.566 | 0.015284 | 8.880174e-2 | 4.04519 | 0.02074 |
| 11 | 1.1 MHz | 7.935 | 0.008932 | 9.284295e-2 | 4.22928 | 0.00741 |
| 12 | 1.2 MHz | 8.288 | 0 | 9.670526e-2 | 4.40522 | 0 |

P_dc = 87.80962 mW, P_ac = 44.54533 mW (with F_R ≡ 1 it would be ΔI²/12·R'_dc = 29.27 mW, so
the skin effect raises the ripple loss by 52 %), P_winding = 132.35496 mW.

The expected value is the 12-harmonic sum, i.e. the model defined by `harmonics: 12`. The
harmonics above 12 would add 0.0253 mW (0.057 % of P_ac), well inside the tolerance, so a tool
that uses more harmonics with the table clamped at 1.2 MHz still passes.

## Tolerance

- R' at a sweep point, F_R, P_ac, P_winding: rel 1 %, the FEM eddy-current tolerance up to
  a/δ ≈ 10 (physics-validation.md; the same rule as `round-wire-skin`). P_ac is a positive
  weighted sum of R'(f_n), so its relative error is bounded by the largest point error. F_R is a
  ratio of two FEM results of the same mesh; its error is usually smaller, the case does not
  rely on that.
- R'_dc and P_dc: rel 0.5 % (static FEM vs. closed form).

Slow: 12 F3 solves plus the static one. `round-wire-skin` (4 solves, a = 1 mm) takes about 3 s
in a debug build, so this case would take ~8 s; it runs in the release `jouleon check` only
(reference-cases.md, slow cases).

## Oracle

`oracle.py` takes R'(f_n) from a numerical solution of the radial diffusion ODE
(`field2d_oracle.round_wire_z_ode`, DOP853 rtol 1e-12, no Bessel functions; asserted against
the Bessel form to 1e-10) and the harmonic currents from Fourier quadrature of the waveform
(QUADPACK QAWO, asserted against the closed form), and sums the loss. Agreement with the case:
≤ 1e-14 relative.
