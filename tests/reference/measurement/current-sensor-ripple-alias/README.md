# Current sensor and sinc³: ripple alias, noise, LSB

Status **`active`**. Tool `measurement_chain`, sensor and converter (#308, package A4). The
question from power electronics: what does a controller sampling at 25.6 kHz see of a
20.1 kHz switching ripple?

## Input

Signal 5 A DC, 1001 samples at 1 µs. Sensor: S = 0.1 V/A, offset 1.65 V, f_bw = 10 kHz, noise
2 mV rms over its bandwidth. Converter: f_data = 25.6 kHz, sinc³, 0 … 3.3 V, 16 bits, 10 µV
rms. Response table at 50 Hz and 20.1 kHz. Generic example values, no part.

## Derivation

- Chain gain |H(f)| = S/√(1 + (f/f_bw)²)·|sin(πfT)/(πfT)|³, T = 1/f_data: 0.099997 V/A at
  50 Hz, 0.7241 mV/A at 20.1 kHz (the pole gives 0.4454, the sinc³ 0.01626).
- Alias after decimation |f − round(f/f_data)·f_data|: 20.1 kHz → 5.5 kHz.
- LSB = 3.3 V/2¹⁶ = 50.35 µV, in A: 0.5035 mA.
- Noise: the sensor noise is white through the pole, density 2 mV/√(π/2·10 kHz) =
  15.96 µV/√Hz; after the sinc³ its variance is density²·∫₀^∞ sinc⁶(fT)/(1 + (f/f_bw)²) df;
  with the converter noise in quadrature 1.2125 mV rms.
- DC: 1.65 + 0.1·5 = 2.15 V, code round(2.15/LSB) = 42 698, value 2.150015 V, estimate
  (value − 1.65)/0.1 = 5.000153 A. Group delay 1.5·T = 58.6 µs; sensor noise bandwidth
  π/2·f_bw = 15.71 kHz.

## Tolerance

Closed forms rel 1e-12 (gain, LSB, delay, noise bandwidth), abs 1e-12 V on the code value.
Noise: rel 5e-4, the bound of the tool's numerical integral (docs of
`MeasurementChain::noise_rms`: below 2e-4); achieved 1e-13.

## Oracle

`oracle.py` evaluates the closed forms and integrates the noise lobe by lobe with scipy over
4000 lobes of the sinc.
