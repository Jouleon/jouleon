# Flyback in CCM: turn-on energy, recovery and output capacitance

Status **`active`** (tool `flyback_losses` with `c_oss` and `e_on_tc`), a variant of
[`../flyback-ccm-clamp-reset`](../flyback-ccm-clamp-reset/).
Oracle: [`tests/oracle/v40_commutation_losses.py`](../../../oracle/v40_commutation_losses.py).

## Operating point

`flyback-ccm-clamp-reset` (48 V to 12 V, 4 A, n = 2, L_m = 100 µH, L_lk = 1 µH, V_cl = 60 V, 100 kHz) at 125 °C with
`e_on_tc` = 3.6·10⁻³ K⁻¹, a rectifier with E_rec = 20 µJ at 20 A and 50 V, and 4 nF from drain to source.

## Model

- **Turn-on.** The switch takes the valley current against V = V_in + n·V_out while the current commutates through L_lk.
  E_on(L)/E_on = V/(V + L_lk·di/dt), di/dt = (I_ref/t_ri)·√(i/I_ref), t_ri = E_on,ref/(V_ref·I_ref), as in
  [`../push-pull-leakage`](../push-pull-leakage/). An estimate; the turn-on time of the datasheet is taken as it is.
- **Recovery** of the rectifier at n·I_on against V_in/n + V_out, linear in both. The E_rec belongs to the di/dt of the
  datasheet; the leakage gives a smaller one, so this is an upper value.
- **Capacitance.** ½·C_oss·V² becomes heat at the turn-on. A datasheet E_off is measured at the terminals and
  holds the energy that charges C_oss, so only the larger of both counts.

## Derivation

1. Currents as in the older case: I_min = 2.248822 A, I_pk = 3.843506 A, I_on = 2.256318 A. V = 48 + 2·12 = **72 V**.
2. t_ri = 60 µJ/(50 V·50 A) = 24 ns, di/dt = 50 A/24 ns·√(2.248822/50) = **0.441827 A/ns**.
   Factor 72/(72 + 441.827) = **0.140125**.
3. E_on = 60 µJ·(2.248822/50)·(72/50)·1.36·0.140125 = **0.740550 µJ**.
4. E_off = 40 µJ·(3.843506/50)·(108/50) = 6.641579 µJ; ½·4 nF·(72 V)² = **10.368 µJ** is larger and counts.
5. Switch: 100 kHz·(0.740550 + 10.368) µJ = **1.110855 W**.
6. Rectifier: 20 µJ·(2·2.256318/20)·(36/50) = 3.249098 µJ, **0.324910 W**.

## Tolerance

`rel_tol` 1e-9 (closed form).
