# Steinmetz fit range, symmetric triangle: inside, no warning

Status **`active`** (P6-CORE-01, #163). Derivation: [`../README.md`](../README.md).

Inline example-ferrite values (k = 1.5 W/m³, α = 1.4, β = 2.5; fit 20 … 500 kHz,
B̂ 0.02 … 0.3 T), triangle f = 100 kHz, ΔB = 0.2 T, D = 0.5, V_e = 3 cm³.

- T = 10 µs, rise and fall 5 µs each, both full swing: f_eq = 1/(2·5 µs) = **100 kHz** for both
  (= f, the symmetric triangle is its own equivalent). B̂ = 0.1 T. All inside: no warning
  (`expect_warnings: []`).
- k_i = k/((2π)^0.4 · 2^1.1 · 2√π·Γ(1.2)/Γ(1.7)); P_v = k_i·0.2^2.5·(10⁵)^1.4·(2·0.5^(−0.4))
  = 44 214.743 W/m³, P_core = P_v·3·10⁻⁶ m³ = 0.1326442 W (`oracle.py`).

Tolerances: see [`../README.md`](../README.md).
