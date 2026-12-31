# Heat sink warming up (thermal network without semiconductor)

Status **`active`**: tool `circuit_losses` (V3.17.4). The project is the example
[`heatsink-warm-up.jouleon`](../../../../examples/projects/heatsink-warm-up.jouleon), embedded unchanged: 40 W into a
plate of 20 J/K, 0.3 K/W to a heat sink of 400 J/K, 1.2 K/W to 25 °C. There is no circuit. The run ends after 900 s,
long before the steady state, and gives every calculated point (`max_points` above their number).

## Derivation

Steady state: the whole heat flows through both resistances, T_sink = T_a + P·R_2 and T_plate = T_sink + P·R_1.
For the distance x from it, x′ = A·x with A = [[−1/(R_1·C_1), 1/(R_1·C_1)], [1/(R_1·C_2), −(1/R_1 + 1/R_2)/C_2]] and
x(0) = T_a − T_end. `oracle.py` takes the two eigenvalues of A from its trace and determinant (time constants of 5.7 s
and 504 s) and the shares of the eigenvectors from x(0).

## Tolerances

rel 1e-9: the solver of the network is exact in time (`heating_curve` of jouleon-core), only rounding is left.
