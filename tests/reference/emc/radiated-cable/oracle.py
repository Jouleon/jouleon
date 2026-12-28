#!/usr/bin/env python3
"""Field strength of a cable with common-mode current (jouleon/jouleon#453): own calculation.

The estimate of Jouleon adds up the complete dipole field of short elements. This script uses
another formulation, the potentials of the current and of its charge:

    E = -j w mu0 Int I t G ds - (1/eps0) grad Phi,   G = exp(-jkR) / (4 pi R)
    Phi = Int q G ds + sum of the end charges,       q = -(dI/ds) / (j w)

The charge at an end of the wire is what the current brings there, I/(jw), except where the wire ends in
the plane. Gauss-Legendre quadrature, the gradient in closed form, images in the ideal plane: horizontal
currents and all charges change their sign. The antenna height is scanned in steps of 5 mm (hanging cable, loop)
or 50 mm (horizontal cable), the direction in steps of 1 degree. A cable whose far end is not open goes down to the
plane there. The loop is a square of four wires with the same current everywhere, so it has no charge. No Jouleon code. NumPy only.

    python3 tests/reference/emc/radiated-cable/oracle.py          # compares with case.json
    python3 tests/reference/emc/radiated-cable/oracle.py --write  # writes case.json
    python3 tests/reference/emc/radiated-cable/oracle.py --table  # values for the tests of jouleon-core
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

C0 = 299792458.0
ETA = 376.730313668
MU0 = ETA / C0
EPS0 = 1 / (ETA * C0)
NODES, WEIGHTS = np.polynomial.legendre.leggauss(24)


def current(end, k, length):
    """Current and derivative over the way d from the far end, largest value 1 on a way of `length`."""
    if end == "low":
        return lambda d: np.cos(k * d), lambda d: -k * np.sin(k * d)
    if end == "open":
        n = math.sin(k * length) if k * length < math.pi / 2 else 1.0
        return lambda d: np.sin(k * d) / n, lambda d: k * np.cos(k * d) / n
    return lambda d: np.exp(1j * k * d), lambda d: 1j * k * np.exp(1j * k * d)


def field(points, rest, end, length, f, antennas, plane, grounded):
    """E (3 components, V/m per A) at every antenna position. `points` from converter to far end;
    `grounded` = (start, end): that end of the wire is in the plane."""
    w = 2 * math.pi * f
    k = w / C0
    cur, der = current(end, k, length)
    p = [np.array(x, float) for x in points]
    ways = [np.linalg.norm(b - a) for a, b in zip(p, p[1:])]
    e = np.zeros((len(antennas), 3), complex)

    def add_a(at, t, i):  # vector potential
        r = antennas[:, None, :] - at[None]
        d = np.linalg.norm(r, axis=2)
        g = np.exp(-1j * k * d) / (4 * math.pi * d)
        e.__iadd__(-1j * w * MU0 * (g * i[None]).sum(1)[:, None] * t[None])

    def add_q(at, q):  # - grad Phi
        r = antennas[:, None, :] - at[None]
        d = np.linalg.norm(r, axis=2)
        g = np.exp(-1j * k * d) / (4 * math.pi * d)
        e.__iadd__(((g * (1 / d + 1j * k) / d * q[None])[:, :, None] * r).sum(1) / EPS0)

    mirror = np.array([1.0, 1.0, -1.0])
    d_end = rest + sum(ways)  # way of the first point from the far end
    d = d_end
    for a, b, length_ in zip(p, p[1:], ways):
        t = (b - a) / length_
        n = max(1, math.ceil(length_ / min(0.05, C0 / f / 10)))
        for m in range(n):
            s = (m + 0.5 + NODES / 2) / n * length_
            ds = WEIGHTS / 2 / n * length_
            at = a + s[:, None] * t
            i = cur(d - s) * ds
            # I flows towards the far end: dI/ds = -dI/dd, q = -(dI/ds)/(jw)
            q = der(d - s) * ds / (1j * w)
            add_a(at, t, i)
            add_q(at, q)
            if plane:
                add_a(at * mirror, t * np.array([-1.0, -1.0, 1.0]), i)
                add_q(at * mirror, -q)
        d -= length_
    for at, i_out, in_plane in ((p[0], cur(d_end), grounded[0]), (p[-1], -cur(rest), grounded[1])):
        if in_plane:
            continue  # charge and image cancel
        q = np.array([-i_out / (1j * w)])
        add_q(at[None], q)
        if plane:
            add_q((at * mirror)[None], -q)
    return e


def received(e, antennas):
    r = np.hypot(antennas[:, 0], antennas[:, 1])
    h = (-antennas[:, 1] * e[:, 0] + antennas[:, 0] * e[:, 1]) / r
    return max(abs(h).max(), abs(e[:, 2]).max())


def bench(length, end, f, plane, distance=1.0, h=0.05):
    a, b = [-length / 2, 0, h], [length / 2, 0, h]
    points, grounded = [a, b], (False, False)
    if plane:
        points.insert(0, [a[0], 0, 0])
        grounded = (True, end != "open")
        if end != "open":
            points.append([b[0], 0, 0])
    antennas = np.array([[0, distance, 0.1]])
    way = length + (0 if not plane else h if end == "open" else 2 * h)
    return received(field(points, 0.0, end, way, f, antennas, plane, grounded), antennas)


def site(length, route, end, f, distance, h=0.8):
    z = np.arange(1.0, 4.0001, 0.005)
    if route == "down":
        down = min(length, h)
        antennas = np.stack([0 * z, 0 * z + distance, z], 1)
        points, rest = [[0, 0, h], [0, 0, h - down]], length - down
        e = field(points, rest, end, length, f, antennas, True, (False, length >= h))
        return received(e, antennas)
    best = 0.0
    z = z[::10]
    for phi in np.radians(np.arange(0, 180.1, 1.0)):
        r = distance + length / 2 * abs(math.cos(phi))
        antennas = np.stack([0 * z + r * math.cos(phi), 0 * z + r * math.sin(phi), z], 1)
        points = [[-length / 2, 0, h], [length / 2, 0, h]]
        if end != "open":
            points.append([length / 2, 0, 0])
        way = length + (0 if end == "open" else h)
        e = field(points, 0.0, end, way, f, antennas, True, (False, end != "open"))
        best = max(best, received(e, antennas))
    return best


def loop(area, f, antennas, h, plane):
    """Largest field over three directions of a square loop, V/m per A: E = -j w A."""
    k = 2 * math.pi * f / C0
    s = math.sqrt(area) / 2
    mirror = np.array([1.0, 1.0, -1.0])
    best = 0.0
    for u, v in (((1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0))):
        u, v, c = np.array(u, float), np.array(v, float), np.array([0, 0, h])
        corners = [c + s * (a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        e = np.zeros((len(antennas), 3), complex)
        for a, b in zip(corners, corners[1:]):
            at = a + (0.5 + NODES[:, None] / 2) * (b - a)
            dl = WEIGHTS[:, None] / 2 * (b - a)
            for p, d in [(at, dl)] + ([(at * mirror, -dl * mirror)] if plane else []):
                r = np.linalg.norm(antennas[:, None, :] - p[None], axis=2)
                e -= 1j * k * ETA * (np.exp(-1j * k * r) / (4 * math.pi * r)) @ d
        best = max(best, received(e, antennas))
    return best


def loop_at(area, f, distance):
    if distance == 1.0:
        at = np.array([[0, 1.0, 0.1]])
        return [loop(area, f, at, 0.05, plane) for plane in (True, False)]
    z = np.arange(1.0, 4.0001, 0.005)
    return [loop(area, f, np.stack([0 * z, 0 * z + distance, z], 1), 0.8, True)]


def db(x):
    return 20 * math.log10(x)


ENDS = ("low", "open", "matched")
ROUTES = ("horizontal", "down")
SOURCES = [
    {"name": "nothing known, 100 MHz", "type": "cable", "length": 1.5, "current": {"f": [100e6], "level": [20.0]}},
    {
        "name": "earthed and hanging, 30 MHz",
        "type": "cable",
        "length": 1.5,
        "route": "down",
        "far_end": "low",
        "current": {"f": [30e6], "level": [20.0]},
    },
    {
        "name": "open and horizontal, 300 MHz",
        "type": "cable",
        "length": 1.0,
        "route": "horizontal",
        "far_end": "open",
        "current": {"f": [300e6], "level": [10.0]},
    },
    {"name": "loop, 200 MHz", "type": "loop", "area": 1e-3, "current": {"f": [200e6], "level": [50.0]}},
]


def un_r10(f):
    """Broadband limit in dBuV/m at 1 m: UN R10, 6.5.2.1, 30 MHz to 400 MHz."""
    if f <= 75e6:
        return 62 - 25.13 * math.log10(f / 30e6)
    return 52 + 15.13 * math.log10(f / 75e6)


def cispr11_a(f, at_30):
    return at_30 if f <= 230e6 else at_30 + 7


#: Antenna distance, limit id, quasi-peak limit over the frequency.
SETUPS = [
    (1.0, "un-r10-component-1m", un_r10),
    (3.0, "cispr11-group1-class-a-3m", lambda f: cispr11_a(f, 50)),
    (10.0, "cispr11-group1-class-a-10m", lambda f: cispr11_a(f, 40)),
]


def band(i, j, level, fields, limit):
    low, high = level + db(min(fields)), level + db(max(fields))
    at = f"/setups/{i}/sources/{j}"
    return [
        (f"{at}/field/0/low", low),
        (f"{at}/field/0/high", high),
        (f"{at}/margins/0/worst/0/margin", limit - high),
    ]


def expected():
    """Paths and values: lowest and highest field over everything that is not known, in dBuV/m."""
    out = []
    for i, (distance, _, limit) in enumerate(SETUPS):
        for j, s in enumerate(SOURCES):
            f, level = s["current"]["f"][0], s["current"]["level"][0]
            if s["type"] == "loop":
                v = loop_at(s["area"], f, distance)
                out += band(i, j, level, v, limit(f))
                continue
            ends = [s["far_end"]] if "far_end" in s else ENDS
            routes = [s["route"]] if "route" in s else ROUTES
            if distance == 1.0:
                v = [bench(s["length"], e, f, plane) for e in ends for plane in (True, False)]
            else:
                v = [site(s["length"], r, e, f, distance) for e in ends for r in routes]
            out += band(i, j, level, v, limit(f))
    return out


def table():
    """The values in tests/radiated.rs of jouleon-core in dB(Ohm/m)."""
    for f in (30e6, 100e6, 300e6):
        print(f"{f / 1e6:.0f} MHz, cable of 1.5 m, far end low, open, matched; loop of 10 cm2")
        for plane in (True, False):
            print(f"  bench, plane {plane}:", *(f"{db(bench(1.5, e, f, plane)):.2f}" for e in ENDS))
        for distance in (3.0, 10.0):
            for route in ROUTES:
                v = (db(site(1.5, route, e, f, distance)) for e in ENDS)
                print(f"  {distance:.0f} m, {route}:", *(f"{x:.2f}" for x in v))
        for distance in (1.0, 3.0, 10.0):
            print(f"  loop, {distance:.0f} m:", *(f"{db(x):.2f}" for x in loop_at(1e-3, f, distance)))


def main():
    if "--table" in sys.argv:
        table()
        return 0
    values = expected()
    path = Path(__file__).resolve().parent / "case.json"
    if "--write" in sys.argv:
        case = {
            "id": "emc/radiated-cable",
            "description": "Field strength of cables with common-mode current and of a small loop at 1 m (bench), 3 m "
            "and 10 m (test site) from 30 to 300 MHz, and the margin to UN R10 and CISPR 11 class A.",
            "source": "numerical: potentials of current and charge, tests/reference/emc/radiated-cable/oracle.py",
            "status": "active",
            "tool": "radiated_emission",
            "input": {"sources": SOURCES, "limits": [s[1] for s in SETUPS]},
            "expected": [{"path": a, "value": round(b, 3), "abs_tol": 0.1} for a, b in values],
        }
        path.write_text(json.dumps(case, indent=2, ensure_ascii=False) + "\n")
    want = {e["path"]: e["value"] for e in json.loads(path.read_text())["expected"]}
    failed = [a for a, b in values if abs(want.pop(a, math.inf) - b) > 1e-3]
    for a, b in values:
        print(f"{a:40} {b:9.3f}", "FAIL" if a in failed else "")
    return 1 if failed or want else 0


if __name__ == "__main__":
    sys.exit(main())
