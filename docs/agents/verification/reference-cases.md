# Reference case format

Reference cases are end-to-end physics checks with independently known results. They live in
`tests/reference/<area>/<case-name>/` and run in every CI build through
`crates/jouleon-cli/tests/reference_cases.rs` and `jouleon check tests/reference`.

Each case runs **through a `jouleon-ai` tool**, the same path the AI assistant and MCP clients
use. So a reference case checks the physics *and* the public interface.

## Folder layout

```
tests/reference/topology/buck-48v-12v-20a-si/
  case.json     input, expected values, tolerances
  README.md     derivation of the expected values, source, tolerance reasoning
  oracle.py     optional: script that computes the expected values (NumPy/SciPy, no Jouleon import)
```

## `case.json`

```json
{
  "id": "topology/buck-48v-12v-20a-si",
  "description": "What is checked, in one or two sentences.",
  "source": "closed form | literature: <reference> | reference solver: <name, version, model> | measurement: <id>",
  "status": "active",
  "tool": "buck_losses",
  "input": { "...": "tool arguments exactly as an MCP client would send them" },
  "expected": [
    { "path": "/high_side/t_j_c", "value": 60.0656108, "rel_tol": 1e-6 },
    { "path": "/low_side/switching_w", "value": 0.0, "abs_tol": 1e-12 }
  ],
  "slow": false
}
```

| Field | Meaning |
|-------|---------|
| `id` | Folder path below `tests/reference/` |
| `status` | `active` (runs) or `pending` (tool not implemented yet; only the format is checked). Pending cases let verifiers write cases *before* the implementation exists (test first). The implementer switches the status to `active` in the PR that adds the tool. |
| `tool` | Name of a tool in `jouleon_ai::tools` |
| `expected[].path` | JSON pointer (RFC 6901) into the tool result |
| `rel_tol` / `abs_tol` | Pass if `|got − want| ≤ max(abs_tol, rel_tol·|want|)`. At least one is required. |
| `slow` | `true` for cases over ~2 s in a debug build (FEM convergence studies, fine meshes); see [Slow cases](#slow-cases) |

## Warnings

`"expect_warnings": ["saturates", …]` lists substrings that must each occur in some entry of
the result's `/warnings` (display texts); `[]` requires no warning at all. The numbers of a
loss-model warning are compared like any other value through `/warning_details`, the
structured list next to `/warnings` (#170): one object per loss-model warning in the same
order, with a `code` and the raw values whose keys carry the unit
(`jouleon_io::loss_warning_json`), e.g. `{"path": "/warning_details/0/b_max_t", "value": 0.4,
"rel_tol": 1e-12}`. Text-only warnings (no loss model behind them) have no entry.

## Slow cases

A case with `"slow": true` runs in one place only: the release-mode `jouleon check tests/reference`
(the `Rust` CI job on Linux and Windows, and `scripts/check.sh`). That run executes every
active case, slow or not, on every PR.

The runner (`jouleon_ai::reference::run_dir`) decides by build profile: **release builds run slow
cases, debug builds skip them**. So the debug `cargo test` (`jouleon-cli` tests `reference_cases`
and `jouleon-cli` test `repository_reference_cases_pass`) still checks their format but does not
run them, and reports each one as `SKIP <id> (slow, skipped in debug builds; …)` plus the count
in the summary (`… skipped, N of them slow`). `jouleon check --json` gives `skip_reason`
(`pending` or `slow`) per case and `skipped_slow` in total.

To run slow cases in debug: `JOULEON_SLOW_CASES=1 cargo test -p jouleon-cli --test reference_cases`,
or the `#[ignore]`d test `cargo test -p jouleon-cli --test reference_cases -- --ignored`.
`JOULEON_SLOW_CASES=0` skips them in a release build.

Mark a case slow when it takes more than ~2 s in a debug build. Never mark a case slow to hide a
failure: it still runs in CI.

## Rules

- The expected value is **never** produced by running Jouleon. Write the derivation in `README.md`;
  for anything beyond a few lines of arithmetic, add `oracle.py` that computes it independently.
- The tolerance has a reason written in `README.md`: arithmetic (1e-9…1e-12), solver stop criterion,
  discretisation error at the given mesh / time step, or the accuracy of the literature value.
- One physical idea per case. Prefer several small cases to one large one.
- Never change an expected value to make a failing case pass without a written reason (a wrong
  derivation is a valid reason; "the code says otherwise" is not).
- Cases are cheap: limits and edge cases (D → 0, ripple = 0, zero current) are welcome.
- Cases live only here in the umbrella and run against exactly the pinned building blocks. Some
  building block repos test against copies (`tests/shared/reference/…` in jouleon-ai and
  jouleon-python, for example); a change to a copied case refreshes the copies with
  `scripts/test-data.sh --sync` in those repos (a cross-repo task, see
  [../README.md](../README.md#cross-repo-tasks)); `scripts/test-data.sh --repo` and
  `scripts/check-all.sh` show which copies differ.
