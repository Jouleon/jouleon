# Implementation instructions: AI tools, MCP, CLI, Python

Role: `interfaces`. Owned paths: the repositories
[jouleon-ai](https://github.com/jouleon/jouleon-ai) (with `jouleon-llm`),
[jouleon-vcs](https://github.com/jouleon/jouleon-vcs) (Git workspaces, since v3.0.0),
[jouleon-mcp](https://github.com/jouleon/jouleon-mcp) and
[jouleon-python](https://github.com/jouleon/jouleon-python) (moved out in R4, #323), and
`crates/jouleon-cli/**` in the umbrella. A change of a tool name or schema in
`jouleon-ai/src/tools.rs` is a contract change: major version of jouleon-ai, and the MCP server,
Python package, CLI and app follow in a cross-repo task ([../README.md](../README.md#cross-repo-tasks)).
Background: [strategy §7–8](../../strategy.md#7-ai-features).

These crates are *access paths* to the core. They contain no physics. If you need a number that
the core cannot produce yet, request a core task; do not compute it here.

## `jouleon-ai` – the single tool definition

- `tools::specs()` lists every tool with name, description and JSON input schema;
  `tools::call(name, args)` executes it. The built-in assistant and the MCP server both use these,
  so a tool exists once.
- Tool names and schemas are a **contract** (external agents rely on them). Adding a tool or an
  optional field is fine; renaming, removing or changing a required field needs an API-change task.
- Naming: `snake_case` verbs (`run_simulation`, `get_losses`), field-simulation tools with prefix
  `field2d_`. Descriptions state units for every number. Results are JSON objects with unit
  suffixes in keys where it helps (`"p_total_w"`, `"t_j_c"`) or a `units` map.
- Errors from the core become a tool error with the core's message, never a made-up value.
- LLM backends (`LlmBackend`): local first (llama.cpp via `llama-cpp-2`, phase 6), cloud strictly
  opt-in. No network call without explicit user consent in the calling app. No API keys in code,
  tests or logs.
- Tests: every tool has a test that calls it through `tools::call` with valid input (checks the
  core result is passed through unchanged) and with invalid input (checks a clean error). A test
  asserts that every spec's schema is valid JSON Schema and names match `call`.

## `jouleon-mcp` – MCP server

- Phase 0: minimal JSON-RPC over stdio, written by hand. Phase 3: switch to the official Rust SDK
  `rmcp` with stdio and Streamable HTTP on localhost, resources (`jouleon://project/...`) and
  prompts.
- The server only maps MCP requests to `jouleon-ai::tools`. No tool logic here.
- HTTP transport binds to `127.0.0.1` only by default.
- Tests: protocol tests that send `initialize`, `tools/list`, `tools/call` as JSON lines and check
  responses; an end-to-end test that runs the `jouleon mcp` binary as a child process.

## `jouleon-vcs` – Git workspaces

- Layer 2: depends on `jouleon-io` and `jouleon-library`; used by `jouleon-ffi` (app), by
  `jouleon-ai` (read-only tool `workspace_changes_since_tag`) and later by the CLI. Plan and
  status: [git-in-the-app.md](../../roadmap/git-in-the-app.md); file layout:
  [project-format.md, "Git workspaces"](../../project-format.md#git-workspaces).
- No physics, no UI: files are compared and chosen, never recalculated. The merge by meaning
  lives in `jouleon_library::merge` and `jouleon_io::workspace`, not here.
- `gix` only for local work; fetch and push through the crate's own smart-HTTP client (ureq,
  rustls with ring, the system's root certificates) and local folder remotes by object copy. No
  libgit2, no `git` program at run time.
- Credentials come from the caller and never reach disk, logs or error texts.

## `jouleon-cli`

- Subcommands map to library calls; output is human-readable by default and `--json` for scripts.
- `jouleon check <dir>` (task P1-VER-01) runs reference cases (format in
  [reference-cases.md](../verification/reference-cases.md)) and exits non-zero on any failure. This
  is the CI entry point for physics validation; keep it fast (< 60 s for all non-slow cases).
- `jouleon diff OLD NEW` and `jouleon merge BASE OURS THEIRS [--path P]` (Git support G2, #353)
  show readable changes and merge two edits by meaning (`jouleon_io::workspace`); `jouleon merge`
  is the Git merge driver of a workspace.
- Exit codes: 0 ok, 1 check failure, 2 usage error.

## `jouleon-py`

- PyO3 + maturin, `abi3-py315`. Functions mirror the tools (same names, same units). Return dicts or
  small classes, not tuples.
- Python tests in `tests/` of jouleon-python (pytest) run with `maturin develop` locally; that
  repo's CI builds the release wheel and runs them (and `examples/`) on CPython 3.15. Release
  wheels are built by the umbrella's release workflow from the pinned tag.

## Done means

`scripts/check.sh` passes in every repo you changed (`scripts/check-all.sh` for a cross-repo change);
every new tool has schema + call tests; MCP and assistant see the same tool list.
