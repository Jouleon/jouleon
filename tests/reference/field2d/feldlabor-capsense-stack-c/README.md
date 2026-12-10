# Feldlabor: capacitive voltage sensor, stacked plates (F4, custom)

Status **`active`**. Tool `field2d_capacitance`, template `custom`. Moves the geometry of the
simulation "Kapazitiver Spannungssensor" of the NILM Feldlabor Android app (`lki1354/NILM_poc`,
`android-app/`) onto Jouleon, with the app's default values.

## Input

Bottom to top, every layer 10 mm wide (x = 0 … 10 mm), Neumann (insulating) sides:

| Shape | Material | y (mm) | Role |
|-------|----------|--------|------|
| `bottom_plate` | copper | 0 … 0.1 | ground electrode |
| `fr4` | ε_r = 4.5 | 0.1 … 0.35 | plate separation d_ip = 0.25 mm |
| `top_plate` | copper | 0.35 … 0.45 | electrode 1 |
| `box` (rest) | ε_r = 2.1 | 0.45 … 1.45 | wire insulation, d_w = 1 mm |
| `conductor` | copper | 1.45 … 1.55 | electrode 0 (the live conductor, drawn flat) |

The plate thickness (0.1 mm instead of 35 µm) does not change C: the electrodes are perfect
conductors and the field lives only in the two dielectric layers. `max_element_size` = 0.125 mm
keeps the mesh small.

## Derivation

With insulating sides the field is uniform in each layer (P1 reproduces it exactly):

C_p2' = ε0·2.1·w/d_w = 185.938 pF/m (conductor – top plate),
C_ip' = ε0·4.5·w/d_ip = 1593.75 pF/m (top plate – bottom plate),
C_p1' = 0 (conductor – bottom plate: every field line from the conductor ends on the top plate).

Maxwell matrix (conductor, top plate; bottom plate is ground):
[[C_p2', −C_p2'], [−C_p2', C_p2' + C_ip']]; the row sum of row 0 is C_p1' = 0.

**What this changes in the app.** The app computes C_p1 = C_p2·C_ip/(C_p2 + C_ip), the series
value that holds only for a floating top plate. In the sensor the top plate is tied to the bias
network, so the conductor does not see the bottom plate at all. On the app's area 0.5 cm²
(w·0.005 m): C_p2 = 0.930 pF, C_ip = 7.97 pF; the app's ΔC = C_p2 − C_p1 = 0.0971 pF, the field
solution's ΔC = C_p2 = 0.930 pF, 9.57 times more (= (C_p2 + C_ip)/C_p2).

## Tolerance

rel 1e-8 (P1 reproduces the exact linear potential, as `plate-c`).

Achieved (release): all four entries below 1e-6 %.

## Oracle

`oracle.py` evaluates the layer capacitances and checks the stored energy at conductor = 1 V,
top plate = 0 V against ∫ε·E²/2 dA by quadrature (1e-11).
