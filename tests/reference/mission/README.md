# Mission (simulation mode 4) reference cases

Cases for `jouleon_core::mission` and `jouleon_core::thermal::ThermalTransient` (V20-CORE-01,
issue #191), written in V20-VER-01 (issue #201). Active since V20-REF: the `jouleon-ai` tools
`simulate_mission` and `rainflow` run them (the contracts below; field names follow the other
thermal tools, `r_th`, `tau`, `c_th`).

Before committing, every expected value was also compared with the core through a scratch
harness that calls `simulate_mission` / `rainflow` directly (not committed; numbers in the
V20-VER-01 review): all pass, the exact update to ≤ 3.5e-15 relative.

## Tool `simulate_mission`

Fixed losses read from a profile channel (no loss model: the tool only passes values through, so
the case checks the thermal integrator, the time grid and the statistics). For a Jouleon project
with a loss model, `load_profile_simulate` is the tool (`examples/buck-drive-cycle-mission`).

```json
{
  "foster": [{ "r_th": 0.5, "tau": 2.0 }]
     | "cauer": [{ "r_th": 0.3, "c_th": 2.0 }], "scheme": "exponential | trapezoidal | backward_euler",
  "profile": { "channels": ["p_w"], "time": [0, 10], "values": [[40], [40]],
               "interpolation": "step | linear", "repeat": 1 },
  "loss_channel": "p_w",
  "h_max": 0.02, "t_ambient": 25.0, "record_every": 1, "record_nodes": false
}
```

Result: `MissionResult` as serialised by serde (`time`, `t_j[source][sample]`,
`node_temperatures[node][sample]`, `t_j_max`, `t_j_min`, `energy`, `cycles[source][k]`
with `range`, `mean`, `count` in counting order, `steps`) plus `units`. Sample 0 is the initial
state; with one segment of length T and `record_every` 1, sample k is t = k·h,
h = T/⌈T/h_max⌉. The oracles read this input through `mission_oracle.tool_input`, which only
renames keys back to the layout they were written for.

## Tool `rainflow`

`{ "series": [x0, x1, …] }` → `{ "cycles": [{ "range", "mean", "count" }, …], "cycles_total",
"reversals" }` with the cycles in counting order (`jouleon_core::mission::rainflow`).

## Cases

| Id | Checks | Expected value | Tolerance |
|----|--------|----------------|-----------|
| `mission/rc-step` | Foster R = 0.5 K/W, τ = 2 s, 40 W step, h = τ/100 (exact update) | T = 25 °C + P·R·(1 − e^(−t/τ)): 32.86939, 37.64241, 42.29329, 44.86524 °C at 1, 2, 4, 10 s; energy 400 J | rel 1e-9 (floating point; acceptance 1 of #191) |
| `mission/rc-step-trapezoidal` | same as one Cauer stage (C = τ/R = 4 J/K), trapezoidal rule | same closed form | abs 0.02 K = 1e-3 of the final rise P·R = 20 K (acceptance 1). Error estimate: local error (h/τ)³/12 per step, global ≈ (h/τ)²/12·(t/τ)·e^(−t/τ)·P·R ≈ 3e-5 K at t = τ; observed 6.1e-5 K |
| `mission/periodic-square` | Foster R = 1 K/W, τ = 10 s; 100 W for 5 s of 20 s; 30 periods | θ_max = P·R·(1 − e^(−t_on/τ))/(1 − e^(−T/τ)) = 45.50542 K, θ_min = θ_max·e^(−(T − t_on)/τ) = 10.15363 K (samples 11700 and 12000 = end of the last on- and off-phase); T_j,max; energy 30·P·t_on = 15 kJ; rainflow cycle 25 (period 26, start-up residue e^(−52)): range θ_max − θ_min = 35.35179 K, count 1 | rel 1e-9 (acceptance 2) |
| `mission/energy-balance` | two-stage Cauer (0.3 K/W, 2 J/K; 0.5 K/W, 60 J/K to ambient), 50 W for 30 s of 60 s, 2 periods, exact scheme, `record_nodes` | node temperatures at 30 s and 120 s from the matrix exponential of C·dθ/dt = −G·θ + P (scipy `expm`, interval by interval); the oracle closes ∫P dt = 3000 J = Σ C_i·θ_i(end) (426.274 J) + ∫ heat to ambient (2573.726 J, quadrature) to 1e-9 | rel 1e-9 (acceptance 3: with exact node temperatures the stored heat is exact, and the heat to ambient is the rest) |
| `mission/rainflow-astm-e1049` | ASTM E1049-85 (2017) §5.4.4, Fig. 6: −2, 1, −3, 5, −1, 3, −4, 4, −2 | counting order (range, mean, count): (3, −0.5, ½), (4, −1, ½), (4, 1, 1), (8, 1, ½), (9, 0.5, ½), (8, 0, ½), (6, 1, ½); histogram 3: 0.5, 4: 1.5, 6: 0.5, 8: 1.0, 9: 0.5 as in the standard's table | abs 1e-12 (exact arithmetic; acceptance 4) |
| `mission/rainflow-hysteresis` | same history with a 4.5 hysteresis gate (#284) | reversals −3, 5, −4, 4, −2; half cycles (8, 1), (9, 0.5), (8, 0), (6, 1) | abs 1e-12 (exact arithmetic) |
| `mission/lifetime-lesit` | tool `lifetime_estimate`, LESIT with the published defaults, 3 cycles over 600 s | N_f = A·ΔT^α·exp(E_a/(k_B·T_m)) per cycle (stdlib oracle `lifetime_oracle.py`), Miner D = Σ n/N_f, repetitions 1/D, life 600 s/D | rel 1e-9 |
| `mission/lifetime-bayerer-miner` | tool `lifetime_estimate`, Bayerer / CIPS 2008, a T_j series counted by the tool | ASTM rainflow of the series, N_f with T_min + 273 and I, V/100, D in µm, Miner sum | rel 1e-9 |

## Derivations

**Single RC.** τ·dθ/dt = −θ + R·P with θ(0) = 0 and constant P has θ(t) = P·R·(1 − e^(−t/τ)).
For piecewise-constant P the same solution holds interval by interval with the start value
θ(t0)·e^(−(t − t0)/τ) added; that is also the exact update the core claims, so the case checks
it to rounding.

**Periodic square load.** Over one period the map θ_k → θ_(k+1) is affine with factor
e^(−T/τ). Its fixed point at the end of the on-phase is the sum of the geometric series of the
period responses, θ_max = P·R·(1 − e^(−t_on/τ))/(1 − e^(−T/τ)); the off-phase decays it to
θ_min = θ_max·e^(−(T − t_on)/τ). Starting from θ = 0 the envelope rises monotonically, so the
global maximum equals the periodic θ_max up to the residue θ_max·e^(−60) after 30 periods.
In the rainflow count of a rising envelope, Y = (p_k, v_k) never contains the start point, so
each period from the second on closes one full cycle (p_k, v_k); the oracle counts it with its
own implementation of the ASTM steps (`mission_oracle.rainflow_astm`).

**Energy balance.** Summing the node equations removes the internal conductances:
P = Σ C_i·dθ_i/dt + θ_last/R_last, so ∫P dt = Σ C_i·θ_i(end) + ∫θ_last/R_last dt. The oracle
computes the node temperatures with the matrix exponential (augmented-matrix form for the
constant input) and the last integral by adaptive quadrature of the same closed form, and
asserts the balance before it returns the temperatures.

**Rainflow.** ASTM E1049-85 §5.4.4 (history not repetitive): read the next reversal; with three
or more points form X (latest range) and Y (previous range); X < Y: read on; else if Y contains
the start point S, count Y as a half cycle and discard its first point (S moves on), otherwise
count Y as one cycle and discard both its points; at the end count every remaining range as a
half cycle. Worked by hand in the V20-VER-01 review; equal to the standard's Fig. 6 table.

## Files

`mission_oracle.py`: closed forms (RC step, periodic extrema, Cauer matrices, `expm` step,
heat to ambient) and the ASTM rainflow implementation. Each case's `oracle.py` imports it.
