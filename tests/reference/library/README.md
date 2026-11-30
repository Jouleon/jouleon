# Library cases (datasheet import)

Cases for the tool `propose_component` (P6-LIB-01, #160). The tool only checks and converts what
the assistant read from a datasheet; it never saves anything. The input values belong to the
**fictional** test datasheet `example-mosfet-650v` (made-up numbers, no real part).

| Id | Tool | Checks | Tolerance |
|----|------|--------|-----------|
| `library/propose-component-units` | `propose_component` | SI prefixes → SI: 45 mΩ = 0.045 Ω, 68 nC = 6.8e-8 C, 120 µJ = 1.2e-4 J, 35 uJ = 3.5e-5 J, 0.4 kV = 400 V, 0.45 °C/W = 0.45 K/W; pages kept | rel 1e-12 (one decimal scaling, exact to the last bit in the implementation; 1e-12 leaves room for a multiply instead of a divide) |
| `library/propose-component-implausible` | `propose_component` | 45 Ω for R_DS(on) (lost "m") is outside 10 µΩ … 20 Ω → error (`expect_error`) | – |

## Derivation

Expected values are the SI prefix definitions (BIPM, *The International System of Units*, 9th
ed., 2019, Table 7: m = 10⁻³, µ = 10⁻⁶, n = 10⁻⁹, k = 10³); °C/W equals K/W because a
temperature difference of 1 °C is 1 K. The candidate lists the fields sorted by key
(`v_ds_max`, `r_ds_on_25`, `q_g`, `e_on`, `e_off`, `e_test_current`, `e_test_voltage`,
`r_th_jc`), so `/candidate/fields/<i>` follows that order. The page is compared exactly
(`abs_tol` 0).
