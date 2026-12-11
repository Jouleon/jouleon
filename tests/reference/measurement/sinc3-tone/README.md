# Tone through a sinc³ converter

Status **`active`**. Tool `measurement_chain`, converter only (#308, package A4).

## Input

A tone x(t) = 1 V·sin(2π·2.3 kHz·t), 501 samples at h = 2 µs (1 ms). Converter: f_data =
10 kHz, sinc order 3, range −1.2 … 1.2 V, 24 bits, no noise. Response table at 2.3, 10 and
20 kHz.

## Derivation

A moving average over T = 1/f_data multiplies a tone by sin(πfT)/(πfT) and delays it by T/2.
Three of them: gain g = (sin(πfT)/(πfT))³ = 0.76663 at fT = 0.23, delay 1.5·T = 150 µs. The
first sample whose window lies inside the signal is at 3·T = 0.3 ms, then every T up to 1 ms
(8 samples), each A·g·sin(2πf(t − 1.5·T)). The response vanishes at every multiple of f_data.
LSB = 2.4 V/2²⁴ = 143 nV, quantisation noise LSB/√12 = 41.3 nV.

## Tolerance

- Samples: abs 0.3 mV. The tool integrates the piecewise-linear samples; each of the three
  averages loses (2πf·h)²/12 = 7.0e-5 of the amplitude, 2.1e-4 in all, so the samples are low
  by up to 1.6e-4 V (measured 1.59e-4 V at the largest sample, all eight −2.09e-4 relative).
  Quantisation adds below 0.1 µV.
- Times, LSB, group delay, gain: rel 1e-12 or abs 1e-12 (closed forms; the zeros are below
  1e-47 in double precision).

## Oracle

`oracle.py` evaluates the closed form and checks the first sample against a direct triple
moving average of the tone by numerical integration (scipy, 1e-9).
