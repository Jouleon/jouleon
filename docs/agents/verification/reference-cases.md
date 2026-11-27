# Reference case format

Reference cases are end-to-end physics checks with independently known results. They live in
`tests/reference/<area>/<case-name>/` and run in every CI build through
`crates/jouleon-ai/tests/reference_cases.rs` (later also through `jouleon check tests/reference`).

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
| `slow` | `true` for cases over ~2 s; later run only in the nightly job |

## Rules

- The expected value is **never** produced by running Jouleon. Write the derivation in `README.md`;
  for anything beyond a few lines of arithmetic, add `oracle.py` that computes it independently.
- The tolerance has a reason written in `README.md`: arithmetic (1e-9…1e-12), solver stop criterion,
  discretisation error at the given mesh / time step, or the accuracy of the literature value.
- One physical idea per case. Prefer several small cases to one large one.
- Never change an expected value to make a failing case pass without a written reason (a wrong
  derivation is a valid reason; "the code says otherwise" is not).
- Cases are cheap: limits and edge cases (D → 0, ripple = 0, zero current) are welcome.
