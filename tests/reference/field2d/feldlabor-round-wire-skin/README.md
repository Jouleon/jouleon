# Feldlabor: skin effect in a 6 mm round wire (F3 planar)

Status **`active`**. Tool `field2d_extract_rl`, template `round_wire`. One of three cases that
move the simulations of the NILM Feldlabor Android app (`lki1354/NILM_poc`, `android-app/`,
simulation "Magnetfeld · Rundleiter") onto Jouleon: same wire, same frequency presets, checked
against the closed form instead of the app's JavaScript.

## Input

Copper σ = 5.8e7 S/m, a = 3 mm (the app's default diameter 6 mm), coaxial return b = 30 mm
(A = 0 on r = b), f = 50, 150, 250, 350, 1000 Hz (the app's presets: mains and its 3rd, 5th, 7th
harmonic, 1 kHz).

## Derivation

As in [`round-wire-skin`](../round-wire-skin/README.md): Z'_int(ω) = k·J0(ka)/(2π·a·σ·J1(ka)),
k = (1 − j)/δ, δ = √(2/(ωμ0σ)); outside the wire H = I/(2πr), so
L' = Im Z'_int/ω + μ0/(2π)·ln(b/a) with μ0/(2π)·ln 10 = 4.60517e-7 H/m. R'_dc = 1/(σπa²) =
6.09789e-4 Ω/m.

| f | δ (mm) | a/δ | R'/R'_dc | R' (Ω/m) | L' (H/m) |
|---|--------|-----|----------|----------|----------|
| 50 Hz | 9.35 | 0.321 | 1.00022 | 6.099239e-4 | 5.105115e-7 |
| 150 Hz | 5.40 | 0.556 | 1.00199 | 6.110010e-4 | 5.104673e-7 |
| 250 Hz | 4.18 | 0.718 | 1.00551 | 6.131461e-4 | 5.103794e-7 |
| 350 Hz | 3.53 | 0.849 | 1.01075 | 6.163413e-4 | 5.102486e-7 |
| 1 kHz | 2.09 | 1.44 | 1.08267 | 6.601982e-4 | 5.084624e-7 |

## Tolerance

rel 1 % (eddy current, as `round-wire-skin`). Below 350 Hz the AC part of R' is under 1 %, so
those points check R'_dc and the L' split; the 1 kHz point (+8.3 %) carries the skin effect.

Achieved (release): R' −0.007 … +0.010 %, L' −0.087 … −0.081 %.

## Oracle

`oracle.py` integrates the radial diffusion ODE (no Bessel functions, `field2d_oracle.round_wire_z_ode`)
and asserts the Bessel form (1e-10) and the low-frequency limit 1 + (a/δ)⁴/48 for a/δ < 0.6.
