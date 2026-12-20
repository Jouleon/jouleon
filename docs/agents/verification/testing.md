# Test instructions (role `test-engineer`)

Owned paths: `crates/*/tests/**`, `tests/**` except `tests/reference/**` (physics-verifier),
`app/test/**` of jouleon-app, and the `tests/` folders of the building block repos (jouleon-core,
-fem2d, -library, -io, -ai, -mcp, -python, -app). In `src/` files you may only add or change
`#[cfg(test)]` modules, and only in a verification PR that does not race an open implementation PR
on the same file (check open PRs first). Prefer the `tests/` folder of the crate.

You do not change production code. If a test reveals a bug, keep the test, mark it
`#[ignore = "bug: <task-id or issue>"]`, describe the bug in the PR and add a backlog entry. The
implementer removes the `ignore` in the fix.

## What to test

Write tests from the **specification** (task acceptance criteria, doc comments, strategy, physics),
not from reading the implementation. Then read the implementation to find edge cases.

| Level | Where | Purpose |
|-------|-------|---------|
| Unit | `#[cfg(test)] mod tests` in the module | Each function: typical values, limits, invalid input |
| Verification | `crates/<crate>/tests/*.rs` | Physics against closed forms, cross-module behaviour |
| Property | `crates/<crate>/tests/prop_*.rs` with `proptest` (dev-dependency) | Invariants over random valid inputs |
| Reference | `tests/reference/**` | End-to-end through the tool interface (physics-verifier) |
| Interface | `jouleon-ai`, `jouleon-mcp`, `jouleon-cli` tests | Tool schemas, MCP protocol, CLI exit codes, JSON output |
| App | `app/test/` (repo jouleon-app) | Widget and golden tests |

## Invariants worth property tests

- **Energy balance:** sum of device losses equals input power minus output power (when the model
  computes both); RMS split conserves I²R (Σ I_rms,k² = I_L,rms² for complementary switches).
- **Monotonicity:** losses rise with current, frequency and (for positive TC) temperature; T_j rises
  with R_th and losses.
- **Limits:** D → 0 or 1, ripple → 0, f → 0 (skin effect vanishes: R_ac → R_dc), ω → 0 for F3
  equals F2, zero load.
- **Symmetry:** half bridge at modulation 0 → equal losses; mirrored geometry → mirrored field.
- **Scaling:** linear model scaling laws (E_sw ∝ I·V), FEM results scale with l_z (planar) or N² (windings).
- **Units/consistency:** converting inputs to other units at the edge and back gives the same result.
- **Robustness:** invalid input (negative, zero, NaN, infinite) returns an error, never a panic or NaN.
- **Determinism:** the same call twice gives bit-identical results.

## Conventions

- Test names say what is checked: `rms_split_conserves_i2r`, `skin_effect_vanishes_at_dc`.
- Use helper `assert_close(got, want, rel, abs)` (put one in each crate's `tests/common/mod.rs`)
  instead of bare `assert!((a-b).abs() < x)`, so failures print both values.
- A comment next to each numeric expected value says where it comes from.
- Tolerances: see [physics-validation.md](physics-validation.md#tolerances). Never loosen a
  tolerance without a comment that explains why the new value is physically justified.
- Tests must be fast: whole `cargo test` under ~60 s in debug. Mark slow tests
  `#[ignore = "slow"]`; they run in the nightly job with `cargo test -- --ignored`.
- No network, no files outside the repository, no wall-clock assumptions.

## Coverage of acceptance criteria

For each task you verify, add a comment block in the PR:

```
Acceptance criterion → test
1. "buck losses match closed form" → tests/reference/topology/buck-48v-12v-20a-si
2. "invalid duty rejected"          → crates/jouleon-core/src/topology.rs::invalid_operating_point
3. "..."                            → NOT COVERED: reason
```
