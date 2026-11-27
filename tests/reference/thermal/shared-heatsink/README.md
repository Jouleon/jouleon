# Two devices on one heat sink (fixed losses)

Status **`active`**: tool `shared_heatsink_temperatures` (P1-AI-03), core `SharedHeatsink`. With
fixed losses the tool does one direct linear network solve (no iteration), so rel 1e-12 holds.
The same tool is used by `thermal/shared-heatsink-coupled` and `thermal/shared-heatsink-runaway`.
Input and result fields as proposed below (the result also has `id` per device, `t_ambient_c` and
`total_w`).

## Proposed tool interface

Input: `t_ambient` (°C), `r_th_sink_ambient` (K/W), `devices`, list of
`{ "id", "p_fixed_w": W, "p_cond_25_w": W (default 0), "alpha_per_k": 1/K (default 0), "r_th_jc": K/W, "r_th_case_sink": K/W }`.
Device loss P_i = p_fixed_w + p_cond_25_w·(1 + alpha_per_k·(T_j,i − 25 °C)).
Result: `t_sink_c` (°C) and `devices`, list (input order) of
`{ "t_j_c": °C, "t_case_c": °C, "power_w": W }`.

## Input

T_a = 40 °C, R_th,sa = 0.4 K/W.
Q1: P = 30 W, R_th,jc = 0.5 K/W, R_th,cs = 0.2 K/W. Q2: P = 12 W, R_th,jc = 0.8 K/W, R_th,cs = 0.3 K/W.
No temperature dependence (losses fixed), so this case checks only the network.

## Derivation

Network: junction_i –R_jc,i– case_i –R_cs,i– sink –R_sa– ambient (reference), i = 1, 2; five
unknown nodes. Each device branch is a series path that ends in the sink, so all heat of device
i flows through its own R_jc,i and R_cs,i, and all heat of both devices through R_sa:

- T_s = T_a + R_sa·(P_1 + P_2) = 40 + 0.4·42 = **56.8 °C**
- T_c,1 = T_s + P_1·R_cs,1 = 56.8 + 6 = **62.8 °C**, T_j,1 = T_c,1 + P_1·R_jc,1 = 62.8 + 15 = **77.8 °C**
- T_c,2 = T_s + P_2·R_cs,2 = 56.8 + 3.6 = **60.4 °C**, T_j,2 = T_c,2 + P_2·R_jc,2 = 60.4 + 9.6 = **70.0 °C**

Coupling through the sink: Q2 alone would have T_j,2 = 40 + 12·1.5 = 58 °C; Q1 raises it by
R_sa·P_1 = 12 K. Different powers and resistances per device catch swapped indices.

`oracle.py` assembles the 5×5 conductance matrix and solves it with `numpy.linalg.solve`, and checks
the energy balance (heat through R_sa = P_1 + P_2).

## Tolerances

rel 1e-12: a direct linear solve of a well-conditioned 5×5 system (conductances 1…5 W/K) is
accurate to a few ulp. If the tool solves the network iteratively, use 10× its stop criterion
instead and write it here.
