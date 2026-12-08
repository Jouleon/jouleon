"""Independent oracle for the saturation cases magnetics/saturation-ferrite-* (#170, v2.12.0).

Standard library only, never imports Jouleon. SI units: Hz, T, m³, W, W/m³, °C.

Tool `magnetics_losses`, core block with the library material `example-ferrite` and a sine flux
density B(t) = b_dc + B̂·sin(2πft). The material values are written out here from the library
table (crates/jouleon-library/src/magnetics.rs, `base_magnetic_materials`, `example-ferrite`:
generic example values, no datasheet), not read from Jouleon:

- Steinmetz k = 1.5 W/m³, α = 1.4, β = 2.5 (f in Hz, B̂ in T);
- fit range f 20 … 500 kHz, B̂ 0.02 … 0.3 T (no temperature bounds);
- B_sat table (25 °C, 0.49 T), (100 °C, 0.39 T); linear between the points, end value held
  outside (as documented for `b_sat_at` / the material's B_sat(T) table).

Expected values:

- largest |B(t)| of the sine: b_max = |b_dc| + B̂;
- B_sat(t_core) = 0.49 T + (0.39 T − 0.49 T)·(t_core − 25 °C)/(100 °C − 25 °C) inside the table;
- saturation warning when b_max > B_sat(t_core) (strict: b_max = B_sat is still on the curve);
  the warning text says "core saturates", its structured form is
  {code: flux_density_above_saturation, b_max_t, b_sat_t} (`warning_details`);
- core loss: for a sine the iGSE equals the original Steinmetz equation
  P_v = k·f^α·B̂^β (Venkatachalam et al., IEEE COMPEL 2002; case losses/steinmetz-ige-sine);
  the DC flux b_dc is not part of it, P_core = P_v·V_e.
"""

from __future__ import annotations

K, ALPHA, BETA = 1.5, 1.4, 2.5
FIT_F = (20e3, 500e3)
FIT_B_PEAK = (0.02, 0.3)
BSAT_TABLE = [(25.0, 0.49), (100.0, 0.39)]
SATURATION_TEXT = "saturates"


def b_sat_at(t: float) -> float:
    (t0, b0), (t1, b1) = BSAT_TABLE
    if t <= t0:
        return b0
    if t >= t1:
        return b1
    return b0 + (b1 - b0) * (t - t0) / (t1 - t0)


def compute(inp: dict) -> dict:
    """Tool-shaped `magnetics_losses` result plus the predicted warnings."""
    core = inp["core"]
    assert core["material"] == "example-ferrite" and "fit_range" not in core
    flux = core["flux"]
    assert flux["kind"] == "sine"
    f, b_peak, b_dc = flux["f"], flux["b_peak"], flux.get("b_dc", 0.0)
    p_v = K * f**ALPHA * b_peak**BETA
    warnings, details = [], []
    # Fit range of the library material (frequency, then peak flux density): none expected.
    assert FIT_F[0] <= f <= FIT_F[1] and FIT_B_PEAK[0] <= b_peak <= FIT_B_PEAK[1]
    b_max = abs(b_dc) + abs(b_peak)
    b_sat = b_sat_at(core["t_core"])
    if b_max > b_sat:
        warnings.append(SATURATION_TEXT)
        details.append({"code": "flux_density_above_saturation", "b_max_t": b_max, "b_sat_t": b_sat})
    return {
        "core": {"p_v_w_per_m3": p_v, "p_core_w": p_v * core["v_e"]},
        "warnings": warnings,
        "warning_details": details,
    }


def check_warnings(case: dict, computed: dict) -> None:
    """The case's expect_warnings must be exactly the oracle's prediction."""
    want = computed["warnings"]
    got = case["expect_warnings"]
    assert got == want, f"expect_warnings {got} but the oracle predicts {want}"
    print(f"  ok   warnings {want}, details {computed['warning_details']}")
