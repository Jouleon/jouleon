# Two chips on a drawn heat sink (steady state)

Status **`active`**: tool `circuit_losses` (V3.16), an own circuit whose thermal network is drawn in the
schematic (jouleon/jouleon#422).

## Input

Two current sources of 60 A and 40 A each feed the antiparallel diode of an `example-igbt-1200v-100a`; the
current is constant, so there is no switching loss. Diode data of the record at 25 °C: V_0 = 1.0 V with
−2 mV/K, r = 8 mΩ with +0.002/K. Thermal network, T_a = 40 °C:

| Part | Value |
|------|-------|
| R1, R2 (chip to sink) | 0.3 K/W, 0.4 K/W |
| Rlat (between the chips) | 0.5 K/W |
| Rsa (sink to ambient) | 0.2 K/W |
| C1, C2, Csink | 0.1 J/K, 0.08 J/K, 2 J/K (no effect in the steady state) |

## Derivation

The loss is linear in the temperature: P_k(T) = V_0(T)·I_k + r(T)·I_k² = p_k + s_k·(T − T_a) with
s_k = V_tc·I_k + r·r_tc·I_k². With the conductance matrix G of the three nodes the rise θ = T − T_a obeys
(G − diag(s))·θ = p, a linear system without iteration: `drawn_two_chips` in `../thermal_oracle.py`.
Rlat carries heat from the warmer chip 1 to chip 2; with swapped or missing coupling the two temperatures
move apart.

The run starts in the steady state (`junction_over_time.start = steady_state`) and must stay there, so the
peak equals the mean.

## Tolerances

rel 1e-7: the start temperature is a fixed point with a stop criterion of about 1e-6 K.
