"""Stdlib-only closed forms for the lifetime and rainflow-hysteresis oracles (v2.10.0, #284).
Independent of Jouleon; written from the publications, not from the code.

- LESIT (Held, Jacob, Nicoletti, Scacco, Poech, "Fast power cycling test for IGBT modules in
  traction application", PEDS 1997): N_f = A·ΔT^α·exp(E_a/(k_B·T_m)), A = 302500,
  α = −5.039, E_a = 9.89e-20 J (0.617 eV), T_m in K (mean junction temperature).
- Bayerer (Bayerer, Herrmann, Licht, Lutz, Feller, "Model for power cycling lifetime of IGBT
  modules – various factors influencing lifetime", CIPS 2008):
  N_f = K·ΔT^β1·exp(β2/(T_min + 273))·t_on^β3·I^β4·V^β5·D^β6 with K = 9.30e14,
  β = (−4.416, 1285, −0.463, −0.716, −0.761, −0.5); I in A per bond foot, V in V/100,
  D in µm.
- Miner (1945): D = Σ n_i/N_f,i; repetitions to failure 1/D; life = duration/D.
- Repeated mission: the life assumes the history repeats, so one pass is counted with its
  residue closed (rotate to the maximum and close; checked against "damage of pass 3 minus
  damage of 2 passes" on random histories when written).
- Rainflow hysteresis gate: a turning point is accepted only after the signal has moved back
  from it by at least h (standard "hysteresis filter"); the residue is counted with the
  three-point ASTM E1049-85 §5.4.4 step list.
"""

from __future__ import annotations

import math

K_B = 1.380649e-23  # J/K, CODATA 2018 exact


def lesit(range_k: float, mean_c: float, a=302500.0, alpha=-5.039, e_a=9.89e-20) -> float:
    return a * range_k ** alpha * math.exp(e_a / (K_B * (mean_c + 273.15)))


def bayerer(range_k, mean_c, t_on, i_bond, v_block, d_bond) -> float:
    t_min = mean_c - range_k / 2.0
    return (9.30e14 * range_k ** -4.416 * math.exp(1285.0 / (t_min + 273.0)) * t_on ** -0.463
            * i_bond ** -0.716 * (v_block / 100.0) ** -0.761 * (d_bond * 1e6) ** -0.5)


def miner(cycles, n_f, duration):
    d = sum(c["count"] / n_f(c["range"], c["mean"]) for c in cycles if c["range"] > 0)
    return {"damage": d, "repetitions": 1.0 / d, "life_s": duration / d,
            "cycles": sum(c["count"] for c in cycles)}


def hysteresis_reversals(x, h):
    """Turning points confirmed by a back-swing >= h (first point kept as start, last point
    as end of history)."""
    pts = [x[0]]
    cand = None  # (value, direction +1 max / -1 min)
    direction = 0
    lo = hi = x[0]
    for v in x[1:]:
        if direction == 0:
            lo, hi = min(lo, v), max(hi, v)
            if hi - lo >= h and h > 0:
                # The start point is a reversal; the first extreme reached away from it is
                # the running candidate.
                if v == hi:
                    pts = [lo] if lo != x[0] else [x[0]]
                    cand, direction = hi, +1
                else:
                    pts = [hi] if hi != x[0] else [x[0]]
                    cand, direction = lo, -1
            continue
        if direction > 0:
            if v > cand:
                cand = v
            elif cand - v >= h:
                pts.append(cand)
                cand, direction = v, -1
        else:
            if v < cand:
                cand = v
            elif v - cand >= h:
                pts.append(cand)
                cand, direction = v, +1
    if cand is not None:
        pts.append(cand)
    return pts


def reversals(x):
    """Turning points of a sequence (plateaus merged), first and last point kept."""
    out = [x[0]]
    for v in x[1:]:
        if v == out[-1]:
            continue
        if len(out) >= 2 and (out[-1] - out[-2]) * (v - out[-1]) > 0:
            out[-1] = v
        else:
            out.append(v)
    return out


def rainflow_repeating(rev):
    """One pass of a history repeated without end: start and close the sequence at its
    largest value (ASTM E1049-85 §5.4.5 idea), then count; the half cycles pair into the
    full cycles each repetition adds."""
    k = max(range(len(rev)), key=lambda i: rev[i])
    return rainflow(reversals(rev[k:] + rev[:k] + [rev[k]]))


def rainflow(rev):
    """ASTM E1049-85 §5.4.4 on a list of reversals; cycles in counting order."""
    out, stack = [], []
    for p in rev:
        stack.append(p)
        while len(stack) >= 3:
            x = abs(stack[-1] - stack[-2])
            y = abs(stack[-2] - stack[-3])
            if x < y:
                break
            if len(stack) == 3:
                out.append({"range": y, "mean": (stack[0] + stack[1]) / 2, "count": 0.5})
                stack.pop(0)
            else:
                a, b = stack[-3], stack[-2]
                out.append({"range": y, "mean": (a + b) / 2, "count": 1.0})
                del stack[-3:-1]
    for a, b in zip(stack, stack[1:]):
        out.append({"range": abs(b - a), "mean": (a + b) / 2, "count": 0.5})
    return out
