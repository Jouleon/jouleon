# Reference cases

Validation cases with known results (analytic solutions, measurements, other simulators).
Phase 0 keeps the analytic checks as unit tests next to the code
(`crates/jouleon-core/src/*`). From phase 1 on, each case here is a project file plus the
expected result, and `jouleon` CLI checks all of them in CI.
