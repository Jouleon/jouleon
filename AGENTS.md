# AGENTS.md – instructions for coding agents

This file is the entry point for every coding agent (Claude Code, Codex, Copilot, Cursor, …)
that works on Jouleon. Claude Code loads it through `CLAUDE.md`. Each crate, each building block
repo and the app has its own `AGENTS.md` with area rules; read the one for the area you change.

## What Jouleon is

Electro-thermal loss simulation for power electronics, plus a planned 2D electrodynamic field
solver. Rust core and Flutter (Dart) UI, connected through `flutter_rust_bridge`. The building
blocks `jouleon-core`, `jouleon-fem2d`, `jouleon-library`, `jouleon-io` (with
`jouleon-surrogate`), `jouleon-vcs` (Git workspaces), `jouleon-ai` (with `jouleon-llm`),
`jouleon-mcp`, `jouleon-python` (`jouleon-py`) and the app `jouleon-app` (Flutter app in `app/`
with its bridge `jouleon-ffi`) live in their own repos of the organisation jouleon and are
pinned here to Git tags (multi-repo split R3–R5; work across repos: `scripts/workspace.sh`, see
[docs/development.md](docs/development.md)). This workspace holds `jouleon-cli`, the end-to-end
checks and the release pipeline, which builds the app at its pinned tag. Desktop first
(Windows, Linux); Android later; macOS and iOS only after the desktop application is finished
(v4.0.0). Local first.

- Strategy, architecture and roadmap: [docs/strategy.md](docs/strategy.md).
- Build commands: [docs/development.md](docs/development.md).
- Multi-agent workflow, roles, ownership and task backlog: [docs/agents/README.md](docs/agents/README.md).

## Commands

```bash
scripts/check.sh            # the verification gate: fmt, clippy -D warnings, tests (run before every handoff)
scripts/check.sh --quick    # fmt + tests of the crates you name: scripts/check.sh --quick -p jouleon-cli
scripts/check-all.sh        # all repos: clones core/fem2d/library next to this one, patches them in, runs every gate
cargo test -p <crate>       # one crate
cargo run -p jouleon-cli -- buck --v-in 48 --v-out 12 --i-out 20 --i-ripple 4 --f-sw 200e3 --t-ambient 40
```

Each building block repo has its own `scripts/check.sh`; `jouleon-python`'s needs Python 3.15.

```bash
scripts/workspace.sh        # cross-repo work: clones the other repos next to this one, [patch] to the local checkouts
scripts/workspace.sh --off  # back to the pinned tags (before committing Cargo.toml or Cargo.lock)
scripts/pins.sh table       # compatibility table of the pins (release notes); check-lock is part of check.sh
```

Where a task happens: [docs/agents/README.md](docs/agents/README.md#repositories) (repositories,
where issues live, [single-repo](docs/agents/README.md#single-repo-tasks) and
[cross-repo](docs/agents/README.md#cross-repo-tasks) tasks).

## Non-negotiable rules

1. **Physics lives only in `jouleon-core` and `jouleon-fem2d`.** `jouleon-ffi`, `jouleon-py`,
   `jouleon-mcp`, `jouleon-cli` and `app/` translate and present; they never compute losses,
   temperatures or fields themselves.
2. **The AI never calculates.** Assistant and MCP call tools from `jouleon-ai::tools`; there is
   exactly one definition per tool.
3. **`jouleon-core` has no I/O** (no files, network, threads, global state, printing) and must
   compile for `aarch64-linux-android` and later `wasm32-unknown-unknown` and `aarch64-apple-ios`
   (Apple targets are not built or checked until the Apple milestone v4.0.0; do not spend work
   on macOS/iOS before that).
4. **SI units everywhere** (V, A, W, Ω, H, F, J, s, Hz, K/W, J/K, S/m). Temperatures in °C at the
   API, temperature *differences* in K. Every public numeric field or parameter states its unit
   in the doc comment. Do not use other units internally (no mm, µH, nF in core code; convert at
   the edges).
5. **Every physics change comes with a verification test** against an independent expected value
   (closed form, literature value, or reference solver), see
   [docs/agents/verification/physics-validation.md](docs/agents/verification/physics-validation.md).
   Never derive the expected value by running the code under test.
6. **Stay inside your task's paths.** Each task names the paths it owns. Changes to shared
   contract files (see below) need a contract task or the integrator.
7. **Never weaken a test to get green.** No deleting, loosening tolerances without a written
   reason in the test, or `#[ignore]` without a linked task id.
8. **No new dependency without a reason** in the PR: licence must be MIT/Apache-2.0/BSD/Zlib or
   similar permissive; no GPL/LGPL/AGPL code linked into the product (Gmsh only as an external
   program). Jouleon itself is AGPL-3.0-or-later plus a commercial licence
   ([LICENSING.md](LICENSING.md)); only permissive dependencies keep the commercial licence
   possible. Pure-Rust crates preferred so mobile and WASM builds keep working.
9. **Library data:** never invent datasheet values for real part numbers. Generic example parts are
   named as such (`example-*`). Every real value carries its source (datasheet name, revision, page).

## Shared contract files

Changes here affect every agent. Only a task that names the file in its `paths`, or the
integrator role, may edit them:

- `Cargo.toml` (workspace) with the pins of all repositories, `Cargo.lock` (regenerate, never
  hand-merge), `.github/workflows/*` and `release-plz.toml` of every repository, the repos
  jouleon-ci (shared workflows, settings scripts) and .github (organisation templates). A pin
  changes through the bump PR of `bump.yml` or a cross-repo task, not by hand in a feature PR.
- `docs/strategy.md`, `AGENTS.md`, `docs/agents/**`
- `LICENSE`, `LICENSING.md`, `CLA.md`, `TRADEMARKS.md`, `CONTRIBUTING.md` (only Lukas decides on
  licence terms)
- public API of the building block crates (`jouleon-core`, `-fem2d`, `-library`, `-io`,
  `-surrogate`, `-ai`, `-llm`, `-mcp`; now in their own repos):
  additive changes are fine inside a task (minor version); renames, removals and signature
  changes need an API-change task and a major version (release-plz runs cargo-semver-checks)
- `src/tools.rs` of `jouleon-ai` (repo jouleon-ai): tool names and input schemas (they are the
  MCP contract)
- `jouleon-ffi/src/api.rs` (repo jouleon-app; generated Dart code depends on it)
- project file schema in `jouleon-io` (repo jouleon-io; needs a version bump and migration)

## Code style

- `cargo fmt`, `cargo clippy --all-targets -- -D warnings` clean.
- Errors: return `jouleon_core::Error` / `Result`, no `panic!`/`unwrap()` on user input in library
  crates. `unwrap()` is fine in tests.
- Doc comment on every public item: what, unit, valid range, reference (equation or source).
- Name physical quantities like the literature: `r_ds_on`, `t_j`, `z_th`, `f_sw`, `delta_skin`.
- Tests live next to the code (`#[cfg(test)] mod tests`) for unit tests and in
  `crates/<crate>/tests/` for cross-module verification tests.
- Everything in the repository and on GitHub is English: code, comments, docs, commit messages,
  issues, PRs, milestones and release notes. Only the German app translation (`app_de.arb`,
  German locale strings, the German store listing) stays German.

## Git and handoff

- One task, one branch, one PR, in the repository of the work. Branch name:
  `agent/<task-id>-<slug>`, e.g. `agent/P1-CORE-02-half-bridge`. A cross-repo task uses the same
  branch name in every repository involved, one PR each with the label `cross-repo`, merged
  bottom-up; every repository above a new tag pins it before the umbrella does
  ([docs/agents/README.md](docs/agents/README.md#cross-repo-tasks)). Work in a separate git
  worktree when several agents run on one repository
  (`git worktree add ../<repo>-<task-id> -b agent/<task-id>-<slug> origin/main`).
- Small commits with an imperative subject line. Rebase on `origin/main` before opening the PR.
- Every commit names the model that implemented it and its effort level in a trailer line at the
  end of the message: `Implemented-by: Claude <model> (effort: <level>)`, e.g.
  `Implemented-by: Claude Sonnet 5.5 (effort: high)` (levels: low, medium, high, xhigh, max).
  A human-written commit uses `Implemented-by: <name> (human)`. Details:
  [docs/agents/README.md](docs/agents/README.md#commit-trailer).
- Before handoff: `scripts/check.sh` of the repository passes (`scripts/check-all.sh` here for a
  cross-repo task) and the work is committed. Then a Claude Fable model (Claude Opus when Fable is not available) reviews the branch,
  **before** the pull request is created; what it finds is fixed in commits of their own on top,
  never amended or squashed, so that the review stays visible in the history
  ([docs/agents/README.md](docs/agents/README.md#fable-review)).
- Then open the PR and fill the PR template (this repo's `.github/pull_request_template.md`,
  the organisation's from jouleon/.github elsewhere), including the verification section.
- A PR that changes physics needs a review from a verification role before merge
  (see [docs/agents/README.md](docs/agents/README.md)).
