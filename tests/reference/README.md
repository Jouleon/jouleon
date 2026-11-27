# Reference cases

Validation cases with independently known results (closed form, literature, measurement, or a
reference solver). They run in CI through `crates/jouleon-ai/tests/reference_cases.rs`, which
calls each case's tool exactly as the AI assistant and the MCP server do.

Format and rules: [docs/agents/verification/reference-cases.md](../../docs/agents/verification/reference-cases.md).
Owner: the `physics-verifier` role.

| Folder | Content |
|--------|---------|
| `topology/` | Analytic converter loss cases (simulation mode 1) |
| `thermal/` | Z_th, Foster/Cauer, thermal networks |
| `transient/` | Phase 4 circuit simulation |
| `field2d/` | Phase 5 FEM cases (Bessel, slot, coax, toroid, microstrip, …) |
