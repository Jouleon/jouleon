# Review checklist

Used by the `physics-verifier` (physics sections) and the `integrator` (all sections) on every PR.
Copy the relevant sections into the review comment and tick them.

## Scope and ownership

- [ ] PR title `[<task-id>] ...`, one task only.
- [ ] Changed files are inside the task's owned paths; any exception is explained.
- [ ] Contract files (see `AGENTS.md`) only changed if the task names them.
- [ ] No upward crate dependency; no physics in ffi/py/mcp/cli/app.
- [ ] Cross-repo task: label `cross-repo` on every PR, links to the other PRs, merge order
      bottom-up; an upper PR pins the lower one by tag before its merge (a `rev` only while it
      waits, never a `path` or a `[patch]` block of `scripts/workspace.sh`).
- [ ] Every commit ends with an `Implemented-by: Claude <model> (effort: <level>)` trailer
      ([docs/agents/README.md](../README.md#commit-trailer)).

## Physics (any change in `jouleon-core`, `jouleon-fem2d`, or library data)

- [ ] Each new formula has a source or derivation in its doc comment.
- [ ] Validity range stated (CCM/DCM, linear/saturated, frequency range, h/δ range) and invalid
      input returns an error.
- [ ] Units: SI in the API and internally; °C vs. K correct; peak vs. RMS explicit; per-length vs.
      total explicit; the ½ factor for losses from peak phasors.
- [ ] Dimensional check of each new equation (do it on paper for at least the main one).
- [ ] Limits and special cases behave (zero current, D → 0/1, f → 0, ω → 0).
- [ ] At least one independent verification test or reference case per new model, with the
      derivation; the expected value is not produced by the code under test.
- [ ] Tolerances are justified; none loosened without reason.
- [ ] Discretised methods: convergence test with the expected order.
- [ ] Conservation (energy, charge) checked where the model allows it.
- [ ] No NaN/inf can leave the function silently.
- [ ] Library values for real parts have a source; examples are named `example-*`.

## Code quality

- [ ] `scripts/check.sh` of the repository passes (CI green; Windows on `main` or with
      `ci:full`); for a cross-repo task `scripts/check-all.sh` in the umbrella.
- [ ] Mobile check passes if dependencies changed (`scripts/check.sh --mobile` or CI job).
- [ ] Public items documented with units; no `unwrap()` on user input in library code.
- [ ] New dependencies: permissive licence, pure Rust or reason given, builds for Android.
- [ ] Interface changes: tool schemas / ffi API / file schema changes are additive or the task is an
      API-change task; `jouleon-io` schema bumps include a migration test. A breaking change
      in a building block is a major version (release-plz and cargo-semver-checks agree).

## Handoff

- [ ] A Claude Fable model (Claude Opus when Fable is not available) reviewed the branch before the PR was created, its findings are fixed in
      commits of their own ([docs/agents/README.md](../README.md#fable-review)).
- [ ] PR template filled (summary, verification evidence, requests to other areas, questions).
- [ ] Follow-up work is in the PR description for the planner, not silently left as TODO in code.
