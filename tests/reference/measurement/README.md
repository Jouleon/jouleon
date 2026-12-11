# Measurement-chain reference cases (#308, package A4)

Tool `measurement_chain` (`jouleon_core::measurement`): a signal through a sensor with one pole,
noise and clamping, and a converter with sinc filter, decimation and quantisation.

| Case | Checks |
|------|--------|
| `sinc3-tone` | every converter sample of a 2.3 kHz tone: sinc(fT)³ gain and 1.5·T delay; zeros at f_data and 2·f_data; LSB, LSB/√12 |
| `current-sensor-ripple-alias` | chain gain of a current sensor and sinc³ at 50 Hz and at a 20.1 kHz ripple folding to 5.5 kHz; LSB in A; noise after the filter; DC estimate |
