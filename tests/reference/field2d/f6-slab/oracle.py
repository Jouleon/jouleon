#!/usr/bin/env python3
"""Oracle for field2d/f6-slab: 1D conduction with uniform source between two fixed
temperatures, T(x) = T_L + (T_R − T_L)·x/L + q·x·(L − x)/(2λ), on a structured Gmsh 2.2 mesh
that this script also generates (``mesh_text``) and compares with the case input.

Usage: python3 tests/reference/field2d/f6-slab/oracle.py  (exit 0 = case.json agrees)
       python3 tests/reference/field2d/f6-slab/oracle.py --print-msh  (the mesh text)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402

# Geometry of the mesh (m): slab 0 ≤ x ≤ L, 0 ≤ y ≤ H, nx × ny squares, each split along the
# same diagonal (right triangles, counter-clockwise).
L, H, NX, NY = 0.01, 0.002, 10, 2


def mesh_text() -> str:
    """Gmsh MSH 2.2 ASCII text of the structured slab mesh, physical surface 1 "slab"."""
    nid = lambda i, j: j * (NX + 1) + i + 1  # noqa: E731 (Gmsh node tags start at 1)
    nodes = [f"{nid(i, j)} {L * i / NX:.17g} {H * j / NY:.17g} 0" for j in range(NY + 1) for i in range(NX + 1)]
    tris = []
    for j in range(NY):
        for i in range(NX):
            tris.append((nid(i, j), nid(i + 1, j), nid(i + 1, j + 1)))
            tris.append((nid(i, j), nid(i + 1, j + 1), nid(i, j + 1)))
    elems = [f"{k + 1} 2 2 1 1 {a} {b} {c}" for k, (a, b, c) in enumerate(tris)]
    return "\n".join(
        ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$PhysicalNames", "1", '2 1 "slab"', "$EndPhysicalNames",
         "$Nodes", str(len(nodes)), *nodes, "$EndNodes", "$Elements", str(len(elems)), *elems, "$EndElements"]
    ) + "\n"


def compute(inp: dict) -> dict:
    assert inp["msh"] == mesh_text(), "case.json msh differs from the generated structured mesh"
    mat = inp["msh_materials"]["slab"]
    lam, q = mat["lambda"], mat["q"]
    b_left, b_right = inp["msh_boundaries"]
    t_l, t_r = b_left["t"], b_right["t"]
    assert b_left["from"][0] == 0.0 and b_right["from"][0] == L

    def t(x):
        return t_l + (t_r - t_l) * x / L + q * x * (L - x) / (2 * lam)

    def dtdx(x):
        return (t_r - t_l) / L + q * (L - 2 * x) / (2 * lam)

    # Heat leaving through a face = −λ·∂T/∂n·H with the outward normal n (−x left, +x right).
    heat_left = lam * dtdx(0.0) * H
    heat_right = -lam * dtdx(L) * H
    assert abs(heat_left + heat_right - q * L * H) < 1e-9 * q * L * H
    return {
        "points": [{"t_c": t(x)} for x, _ in inp["points"]],
        "boundaries": [{"heat_w_per_m": heat_left}, {"heat_w_per_m": heat_right}],
        "t_max_c": max(t(L * i / NX) for i in range(NX + 1)),
        "source_w_per_m": q * L * H,
    }


if __name__ == "__main__":
    if "--print-msh" in sys.argv:
        print(mesh_text(), end="")
        sys.exit(0)
    oracle_util.run(__file__, compute, rel_tol=1e-12)
