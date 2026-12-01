# Optimizer reference cases (V20-CORE-03 #193, V20-IO-02 #197; written in V20-VER-01 #201)

## `optimize/buck-f-sw-isothermal` (active)

Tool `optimize_design`: `{"mode": "optimize", "project": <project with optimizer settings>}`,
i.e. `jouleon_io::optimize` with the project's `optimizer` block; the optimum is
`/proposal/parameters/0/value` (x, Hz) and `/proposal/objective_value` (P, W). The case is `examples/projects/buck-optimizer.jouleon` with
T_a = 25 °C, r_case_ambient = 0 and Z_th,jc replaced by one Foster element of 1 µK/W, so T_j is
25 °C to about 3 µK (R_DS(on) = R_25), and `x_tol` 1e-8.

Derivation (synchronous buck, CCM with I_v = I − ΔI/2 > 0 on all of [16, 200] kHz: at 16 kHz
ΔI = 56.25 A, I_v = 1.9 A; HS hard switched, LS ZVS):

```text
ΔI(f) = k/f,  k = (V_in − V_out)·D/L = 36·0.25/10 µH = 9e5 A·Hz
P(f)  = R·(I² + ΔI²/12)                                          (D + (1 − D) = 1)
      + f·(E_on·(I − ΔI/2) + E_off·(I + ΔI/2))·V_in/(I_ref·V_ref)
      = R·I² + R·k²/(12·f²) + f·(E_on + E_off)·I·V_in/(I_ref·V_ref) + (E_off − E_on)·k/2·V_in/(I_ref·V_ref)
dP/df = 0 → f* = (R·k²·I_ref·V_ref / (6·(E_on + E_off)·I·V_in))^(1/3)
```

example-si-100v (R_25 = 4 mΩ, E_on + E_off = 100 µJ at 50 A, 50 V), I = 30 A, V_in = 48 V:
f* = (9.375e12)^(1/3) = 21 085.8166 Hz, P(f*) = 5.249014557 W (from `topology/buck_oracle.py`).
The oracle also minimises the full buck-oracle loss numerically (scipy bounded, xatol 1e-6 Hz):
agreement 1.5e-8. Tolerances: f rel 1e-5 (P is flat at the minimum, so a comparison search
resolves f only to about √ε relative of P; the io test uses the same bound); P rel 1e-7 (the
1 µK/W path raises T_j by ≈ 3 µK and R_DS(on) by ≈ 2e-8). Scratch harness through
`jouleon_io::optimize`: f 21 085.8169 Hz (+1.1e-8), P +1.6e-8.

## Closed forms without a tool

`tests/oracle/optimizer_closed_forms.py` checks numerically the two closed forms of issue #193
that no project parameter can express: a·x + b/x → x* = √(b/a), f(x*) = 2√(ab) (the parameter
sets of `crates/jouleon-core/src/optimize/tests.rs`), and the parallel-device count
P(n) = I²R/n + n·P_sw → n_c = I·√(R/P_sw), integer optimum ⌊n_c⌋ or ⌈n_c⌉ by comparing P (not
plain rounding: n is optimal when n(n − 1) ≤ n_c² ≤ n(n + 1)).
