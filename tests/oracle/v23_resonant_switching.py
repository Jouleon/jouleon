#!/usr/bin/env python3
"""Oracle for the switched current of the resonant converters in mode 1 (V23-CORE-08, #239).

The mode-1 model (``crates/jouleon-core/src/topology/resonant.rs``) takes the current of the
driving bridge at its switching instants from the first-harmonic approximation (FHA): the
driving current I_d·sin(θ − φ) at θ = 0 (turn-on) and θ = π (turn-off), i_off = +|I_d|·sin φ.
This script compares that value with the exact ideal circuit at the same DC voltages and
switching frequency (event-driven matrix-exponential model with Newton shooting of
``v23_resonant_lib``; the turn-off current is −i_s(0) by half-wave symmetry) and with the
earlier model, the triangular magnetizing peak n·V_2/(4·f_sw·L_m), and checks the deviations
stated in the module documentation:

- CLL / LLC tank of Hillers, Christen, Biela, EPE-PEMC 2012 (450 V, n = 12.5,
  L_s = L_p = 172 µH, C_s = 7.5 nF), 30 V at 150 kHz (above resonance, inductive):
  FHA 6.030 A, exact 5.724 A (+5.4 %), magnetizing peak 3.634 A;
- CLLC template tank (n = 1, L_r1 = L_r2 = 30 µH, C_r = 37.5 nF, L_m = 150 µH), 400 V → 380 V
  at 162 kHz: FHA 5.804 A, exact 6.022 A (−3.6 %);
- the CLL at 36 V, 110 kHz (below resonance, capacitive): FHA −4.820 A, exact −5.946 A
  (−19 %, same sign), magnetizing peak +5.946 A (wrong sign).

Standard library and NumPy only; never imports Jouleon.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close  # noqa: E402
from v23_resonant import startup  # noqa: E402
from v23_resonant_lib import Cll, Cllc, fha_cll, fha_cllc  # noqa: E402

CLL = dict(n=12.5, l_s=172e-6, c_s=7.5e-9, l_p=172e-6)
CLLC = dict(n=1.0, l_r1=30e-6, c_r1=37.5e-9, l_r2=30e-6, c_r2=37.5e-9, l_m=150e-6)
# Shooting residual < 1e-9 of the state: the exact currents are good to far better than the
# rounding of the stated values (4 digits); the deviations are checked to 0.1 percentage points.
DIGITS = 5e-4


def cll_point(v_out, f):
    a = (450.0, v_out, CLL["n"], CLL["l_s"], CLL["c_s"], CLL["l_p"], f)
    fha = -fha_cll(*a)["i_switch_a"]
    m = Cll(*a)
    s = m.steady_state(startup(m, 3))
    assert s["residual"] < 1e-9, s["residual"]
    return fha, -s["x0"][0], CLL["n"] * v_out / (4 * f * CLL["l_p"])


def cllc_point(v_out, f):
    c = CLLC
    a = (400.0, v_out, c["n"], c["l_r1"], c["c_r1"], c["l_r2"], c["c_r2"], c["l_m"], f)
    fha = -fha_cllc(*a)["i_switch_a"]
    m = Cllc(*a)
    s = m.steady_state(startup(m, 4))
    assert s["residual"] < 1e-9, s["residual"]
    return fha, -s["x0"][0], c["n"] * v_out / (4 * f * c["l_m"])


def main() -> int:
    fha, exact, peak = cll_point(30.0, 150e3)
    print(f"CLL 30 V 150 kHz: FHA {fha:.6f} A, exact {exact:.6f} A, magnetizing peak {peak:.6f} A")
    assert_close("CLL 150 kHz FHA", fha, 6.029615, DIGITS)
    assert_close("CLL 150 kHz exact", exact, 5.723538, DIGITS)
    assert_close("CLL 150 kHz deviation", fha / exact - 1, 0.054, 0.0, 1e-3)
    assert_close("CLL 150 kHz peak", peak, 3.6337, DIGITS)

    fha, exact, _ = cllc_point(380.0, 162e3)
    print(f"CLLC 380 V 162 kHz: FHA {fha:.6f} A, exact {exact:.6f} A")
    assert_close("CLLC 162 kHz FHA", fha, 5.803667, DIGITS)
    assert_close("CLLC 162 kHz exact", exact, 6.022234, DIGITS)
    assert_close("CLLC 162 kHz deviation", fha / exact - 1, -0.036, 0.0, 1e-3)

    fha, exact, peak = cll_point(36.0, 110e3)
    print(f"CLL 36 V 110 kHz: FHA {fha:.6f} A, exact {exact:.6f} A, magnetizing peak {peak:.6f} A")
    assert fha < 0 and exact < 0 < peak, (fha, exact, peak)
    assert_close("CLL 110 kHz FHA", fha, -4.8197, DIGITS)
    assert_close("CLL 110 kHz exact", exact, -5.9461, DIGITS)
    assert_close("CLL 110 kHz deviation", fha / exact - 1, -0.189, 0.0, 1e-3)
    print("passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
