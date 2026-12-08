"""Closed form of the long cored solenoid used by the axisymmetric v2.9.0 cases
(``axisym-solenoid-core-l``, ``axisym-solenoid-saturation``, ``axisym-f5-rl-step``).

Standard library only, no Jouleon. SI units.

Geometry (r–z half plane of a body of revolution, height H, read from the case model): core
0 ≤ r ≤ a, stranded winding a ≤ r ≤ b with N turns spread uniformly over its r–z cross-section,
air to r = c. The model has **no** Dirichlet boundary: the natural condition ∂ψ/∂n = 0 gives
B_r = 0 on the top and bottom faces and B_z = 0 on r = c, so the field is exactly the one of an
infinitely long solenoid (period H), whatever the size of the air region.

Ampère around a rectangle that closes outside the winding: H_z = N·I/H =: H0 in the core and
H_z(r) = H0·(b − r)/(b − a) in the winding, 0 outside (Jackson §5.18 / any EM text). The core
carries B_core = μ0·μ_r·H0 (linear) or B(H0) from the B-H law (uniform H, so no
interpolation of a table between nodes is involved when H0 is a table point).

Flux through the circle of radius r in the winding:
Φ(r) = B_core·π·a² + 2π·μ0·H0/(b − a)·[b·(r² − a²)/2 − (r³ − a³)/3].
Flux linkage of the uniformly distributed turns (turn density N/((b − a)·H) per r–z area):
Ψ = N/(b − a)·∫_a^b Φ(r) dr
  = N·B_core·π·a² + N·2π·μ0·H0/(b − a)²·{b/2·[(b³ − a³)/3 − a²(b − a)] − [(b⁴ − a⁴)/4 − a³(b − a)]/3}.
"""

from __future__ import annotations

import math

MU0 = 1.25663706212e-6  # H/m, CODATA 2018


def geometry(model: dict) -> dict:
    """a, b, c, H (m) and N from the case model (shapes box, core, winding; one conductor)."""
    assert model["model_kind"]["kind"] == "axisymmetric"
    assert model["boundary_conditions"] == [], "the closed form needs the natural boundary"
    s = {x["name"]: x for x in model["shapes"]}
    box, core, wdg = s["box"], s["core"], s["winding"]
    assert box["x0"] == core["x0"] == 0.0 and core["x1"] == wdg["x0"]
    for x in (box, core, wdg):
        assert x["type"] == "rectangle" and x["y0"] == 0.0 and x["y1"] == box["y1"]
    (cond,) = model["conductors"]
    assert cond["kind"] == "stranded" and cond["shapes"] == ["winding"]
    return {"a": core["x1"], "b": wdg["x1"], "c": box["x1"], "h": box["y1"], "n": cond["turns"]}


def flux_linkage(g: dict, current: float, b_core: float) -> float:
    """Ψ in Wb of the winding at `current` (A) with the core flux density `b_core` (T)."""
    a, b, n = g["a"], g["b"], g["n"]
    h0 = n * current / g["h"]
    inner = b / 2 * ((b**3 - a**3) / 3 - a * a * (b - a)) - ((b**4 - a**4) / 4 - a**3 * (b - a)) / 3
    return n * b_core * math.pi * a * a + n * 2 * math.pi * MU0 * h0 / (b - a) ** 2 * inner


def inductance(g: dict, mu_r: float) -> float:
    """L = Ψ/I in H with a linear core of relative permeability `mu_r`."""
    return flux_linkage(g, 1.0, MU0 * mu_r * g["n"] / g["h"])


def mu_r_of(model: dict) -> float:
    """μ_r of the linear core material."""
    core = next(m for m in model["materials"] if m["name"] == "core")
    assert "bh_curve" not in core
    return core["mu_r"]
