#!/usr/bin/env python3
"""Oracle for measurement/current-sensor-ripple-alias: current sensor with one pole and a sinc³
converter.

- Chain gain at f: S/√(1 + (f/f_bw)²)·|sin(πfT)/(πfT)|³, T = 1/f_data.
- Alias after decimation: |f − round(f/f_data)·f_data|.
- Noise: the sensor noise is white through the pole with total noise_rms over its noise
  bandwidth π/2·f_bw, so its density is noise_rms/√(π/2·f_bw); after the sinc³ the variance is
  density²·∫₀^∞ |sinc(fT)|⁶/(1 + (f/f_bw)²) df (scipy quad, lobe by lobe), plus the converter
  noise in quadrature.
- DC estimate of 5 A: the code of 1.65 + 0.1·5 = 2.15 V on 16 bits over 3.3 V, referred back.

Usage: python3 tests/reference/measurement/current-sensor-ripple-alias/oracle.py
"""

import math
import sys
from pathlib import Path

from scipy import integrate

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    s, c = inp["sensor"], inp["converter"]
    fd, fbw, sens = c["f_data"], s["f_bw"], s["sensitivity"]
    t_per = 1.0 / fd

    def sinc3(f: float) -> float:
        u = math.pi * f * t_per
        return 1.0 if u == 0 else (math.sin(u) / u) ** 3

    def gain(f: float) -> float:
        return abs(sens) / math.sqrt(1 + (f / fbw) ** 2) * abs(sinc3(f))

    response = [{"gain": gain(f), "alias_hz": abs(f - round(f / fd) * fd)} for f in inp["frequencies"]]
    # Noise integral, lobe by lobe up to 4000 lobes, then the f^-8 tail bound (negligible).
    g = lambda f: sinc3(f) ** 2 / (1 + (f / fbw) ** 2)  # noqa: E731
    total = sum(integrate.quad(g, k * fd, (k + 1) * fd, epsabs=0, epsrel=1e-12)[0] for k in range(4000))
    density = s["noise_rms"] / math.sqrt(math.pi / 2 * fbw)
    noise = math.hypot(density * math.sqrt(total), c["noise_rms"])
    lsb = (c["v_max"] - c["v_min"]) / 2 ** c["bits"]
    v = s["offset"] + sens * inp["signal"]["x"][0]
    code = round((v - c["v_min"]) / lsb)
    value = c["v_min"] + code * lsb
    return {
        "response": response,
        "lsb_input": lsb / abs(sens),
        "noise_rms_v": noise,
        "group_delay_s": 1.5 * t_per,
        "sensor_noise_bandwidth_hz": math.pi / 2 * fbw,
        "values_v": [value],
        "estimate": [(value - s["offset"]) / sens],
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
