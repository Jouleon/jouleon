# Library cases (datasheet import)

Cases for the tool `propose_component` (P6-LIB-01, #160). The tool only checks and converts what
the assistant read from a datasheet; it never saves anything. The input values belong to the
**fictional** test datasheet `example-mosfet-650v` (made-up numbers, no real part).

| Id | Tool | Checks | Tolerance |
|----|------|--------|-----------|
| `library/propose-component-units` | `propose_component` | SI prefixes → SI: 45 mΩ = 0.045 Ω, 68 nC = 6.8e-8 C, 120 µJ = 1.2e-4 J, 35 uJ = 3.5e-5 J, 0.4 kV = 400 V, 0.45 °C/W = 0.45 K/W; pages kept | rel 1e-12 (one decimal scaling, exact to the last bit in the implementation; 1e-12 leaves room for a multiply instead of a divide) |
| `library/propose-component-energy-prefix` | `propose_component` | 25 µJ read as 25 J (inside 0 … 100 J) at 400 V / 15 A: E/(V·I) = 4.17 ms outside 1 ns … 10 µs → error (`expect_error`) | – |
| `library/propose-component-implausible` | `propose_component` | 45 Ω for R_DS(on) (lost "m") is outside 10 µΩ … 20 Ω → error (`expect_error`) | – |

## Derivation

Expected values are the SI prefix definitions (BIPM, *The International System of Units*, 9th
ed., 2019, Table 7: m = 10⁻³, µ = 10⁻⁶, n = 10⁻⁹, k = 10³); °C/W equals K/W because a
temperature difference of 1 °C is 1 K. The candidate lists the fields sorted by key
(`v_ds_max`, `r_ds_on_25`, `q_g`, `e_on`, `e_off`, `e_test_current`, `e_test_voltage`,
`r_th_jc`), so `/candidate/fields/<i>` follows that order. The page is compared exactly
(`abs_tol` 0).

### Energy cross-check (`propose-component-energy-prefix`)

With linear voltage and current ramps the switching energy is E ≈ ½·V·I·(t_r + t_f)
(Graovac, Pürschel, *IGBT Power Losses Calculation Using the Data-Sheet Parameters*, Infineon
AN v1.1, 2009, section 3), so t_eq = E/(V_test·I_test) is of the order of the switching times:
~1 ns for GaN up to a few µs for large IGBT modules with high R_G. The tool accepts
1 ns ≤ t_eq ≤ 10 µs. Here t_eq = 25 J/(400 V · 15 A) = 4.17·10⁻³ s, three decades above the
bound; with the correct 25 µJ it would be 4.17 ns, inside. The single-value range of E
(0 … 100 J) cannot catch this, the cross-check does.
