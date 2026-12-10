# Feldlabor: coupling capacitance of conductor and copper band (F4, custom)

Status **`active`**. Tool `field2d_capacitance`, template `custom`. Moves the simulation
"Coaxial field probe" of the NILM Feldlabor Android app (`lki1354/NILM_poc`, `android-app/`)
onto Jouleon.

## Input

Three nested circles: `conductor` copper r = 3 mm (the app's default diameter 6 mm, electrode at
1 V), `insulation` PVC ε_r = 3.5 to b = 5 mm (the app's gap of 2 mm from the conductor surface to
the band), `band` copper to 5.5 mm (ground electrode). The cross-section is planar, so the case
checks C per metre; the app's 10 mm wide band is C = C'·0.01 m without the edge fringing.

## Derivation

Gauss's law, E(r) = λ'/(2π·ε·r) between a and b:

C' = 2π·ε0·ε_r/ln(b/a) = 381.175 pF/m, W' (1 V) = C'/2 = 190.587 pJ/m.

For the app's operating point: C = 3.81175 pF on 10 mm, I = 2π·50 Hz·C·230 V = 0.275 µA RMS,
E_max = Û/(a·ln(b/a)) = 652.5 V/m per volt peak, 212 kV/m at 325 V peak.

## Tolerance

rel 0.5 % (custom model vs. closed form, as `custom-coax-c`).

Achieved (release): C' +0.0019 %, W' +0.0019 %.

## Oracle

`oracle.py` evaluates the closed form and checks W' = ∫ε·E²/2 dA by quadrature (1e-11).
