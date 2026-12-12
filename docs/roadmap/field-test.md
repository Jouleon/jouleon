# Field test (issue #153): procedure for Lukas

A checklist for the field test with version 2.2.0, about 1 to 2 hours. Please report errors found
as a separate issue (label `bug`) or in the project thread, with the project file if possible.

## Desktop (Windows or Linux)

1. Install: MSI or AppImage from the release; the first start shows the project page.
2. Template project: create a buck with real values of an own converter, "Calculate", is the
   loss balance plausible? Export the report as PDF and look through it.
3. Own circuit (new in 2.2):
   - File › New › "Take circuit from the schematic editor" or SPICE netlist.
   - Under "Parts" choose a library part for every MOSFET/IGBT.
   - Set "Thermal" to "Coupled", enter R_th per part, "Calculate": look at losses and T_j,
     compare with your own expectation or measurement.
   - Create and calculate a sweep (e.g. load resistance or ambient temperature).
   - Export the report as PDF.
4. 2D field: calculate a field map with about 10 000 triangles and watch for smooth display
   when zooming/panning (frame time on a real GPU, #144).

## Android (Pixel 10 Pro)

1. Install the APK, open a project and calculate.
2. Schematic (new in 2.2, "Schematic" at the bottom): tap a symbol in the bar, tap into the
   area; move a part with one finger; zoom with two fingers; draw a wire and finish it with
   double tap or ✓; switch "Properties" and "Simulation" at the bottom.
   Is everything easy to hit with a finger?

## Optional

- Measurement data (losses or temperatures of a real converter) for a first validation:
  project file and measured values into the issue.
- FEMM run of the busbar AC case (BETA-VER-01).

## Feedback

Per item: fits / does not fit (with a short description). What is missing or awkward goes into
the project thread as a wish.
