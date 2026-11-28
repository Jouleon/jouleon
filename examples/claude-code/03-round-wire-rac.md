# 3. R_ac of a round wire (2D field solver)

Geometry: a solid copper round wire, radius a = 1 mm, σ = 58 MS/m, μ_r = 1, with a coaxial
thin return conductor at r = 10 mm (A = 0 there). Frequencies 0 (DC), 1, 10, 100 and 400 kHz.

Reference case: [`tests/reference/field2d/round-wire-skin`](../../tests/reference/field2d/round-wire-skin)
(Bessel closed form Z'(ω) = k·J0(ka)/(2π·a·σ·J1(ka)) plus μ0/(2π)·ln(b/a), checked by an
independent radial-ODE oracle).

## Prompt

No project file and no MCP prompt are needed:

```text
What is the AC resistance per metre and the inductance per metre of a solid copper round wire,
radius 1 mm, conductivity 58 MS/m, with a coaxial return at 10 mm radius, at DC, 1 kHz,
10 kHz, 100 kHz and 400 kHz? Use the Jouleon field solver and give the skin depth too.
```

## Expected tool call

One call of `field2d_extract_rl` with SI arguments (m, S/m, Hz):

```json
{
  "template": "round_wire",
  "geometry": { "radius": 0.001, "r_return": 0.01 },
  "materials": { "sigma": 58000000.0, "mu_r": 1.0 },
  "frequencies": [0, 1000, 10000, 100000, 400000]
}
```

Watch the units: `radius` 0.001 (m, not 1 mm), `sigma` 5.8e7 (S/m). A call with millimetres
gives a wire a thousand times larger and wrong results; the tool cannot detect that.

## Expected answer

Values from `field2d_extract_rl` (default mesh, about 9 000 to 12 000 triangles; rounded
here to 5 significant digits):

| f | R' (Ω/m) | L' (H/m) | δ (m) |
| --- | ---: | ---: | ---: |
| 0 (DC) | 5.4887e-3 | 5.1007e-7 | n/a |
| 1 kHz | 5.4946e-3 | 5.1005e-7 | 2.0898e-3 |
| 10 kHz | 6.0388e-3 | 5.0762e-7 | 6.6085e-4 |
| 100 kHz | 1.4610e-2 | 4.8080e-7 | 2.0898e-4 |
| 400 kHz | 2.7685e-2 | 4.7059e-7 | 1.0449e-4 |

The tool returns R' and L' per frequency (`r_ohm_per_m`, `l_h_per_m`, `delta_skin_m`), not
the ratio R_ac/R_dc. If you ask for the ratio, Claude should say that it is not a tool output
(see `CLAUDE.md`) rather than divide the numbers itself; the reference case lists it.

Without Claude:

```bash
python -c "import jouleon, json; print(json.dumps(jouleon.field2d_extract_rl(template='round_wire', \
  geometry={'radius': 1e-3, 'r_return': 1e-2}, materials={'sigma': 58e6, 'mu_r': 1.0}, \
  frequencies=[0, 1e3, 1e4, 1e5, 4e5]), indent=1))"
```

## Check against the reference case

`tests/reference/field2d/round-wire-skin/case.json` uses the same geometry at 1, 10, 100 and
400 kHz (`results/0` … `results/3`, no DC entry) with a 1 % tolerance (FEM eddy currents,
`docs/agents/verification/physics-validation.md`):

| f | expected R' (Ω/m) | tool R' | rel. dev. | expected L' (H/m) | tool L' | rel. dev. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 kHz | 5.494091e-3 | 5.494637e-3 | +1.0e-4 | 5.104897e-7 | 5.100457e-7 | −8.7e-4 |
| 10 kHz | 6.039784e-3 | 6.038765e-3 | −1.7e-4 | 5.080219e-7 | 5.076165e-7 | −8.0e-4 |
| 100 kHz | 1.460731e-2 | 1.461029e-2 | +2.0e-4 | 4.812002e-7 | 4.807984e-7 | −8.3e-4 |
| 400 kHz | 2.768661e-2 | 2.768513e-2 | −5.4e-5 | 4.709423e-7 | 4.705853e-7 | −7.6e-4 |

The DC value can be checked against R'_dc = 1/(σπa²) = 5.48800e-3 Ω/m from the case
`README.md` (tool: 5.48865e-3 Ω/m). The `README.md` there also lists R'/R'_dc = 1.00109,
1.10052, 2.66163 and 5.04484 for the four frequencies.

```bash
jouleon check tests/reference/field2d/round-wire-skin
# PASS  field2d/round-wire-skin
```

The FEM numbers depend on the mesh: with `fineness` 2 the L' deviation drops to about
−3e-4 here, while R' stays within ±1e-3 of the closed form. For a convergence study use the tool
`field2d_convergence` (reference case `field2d/mesh-convergence-round-wire`).
