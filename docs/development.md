# Development

## Layout

```
Cargo.toml            Rust workspace (building blocks pinned to Git tags)
crates/
  jouleon-cli/        command line `jouleon` (also runs the MCP server and the reference cases)
tests/reference/      reference cases for validation
docs/strategy.md      implementation strategy
```

Building blocks in their own repositories of the organisation jouleon:

| Repo | Crates | Content |
|---|---|---|
| [jouleon-core](https://github.com/jouleon/jouleon-core) | `jouleon-core` | solver (nodal analysis), loss models, thermal models, T_j coupling |
| [jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d) | `jouleon-fem2d` | 2D field solver |
| [jouleon-library](https://github.com/jouleon/jouleon-library) | `jouleon-library` | part library |
| [jouleon-io](https://github.com/jouleon/jouleon-io) | `jouleon-io`, `jouleon-surrogate`, `jouleon-sketch`, `jouleon-sketch-parts` | project format `.jouleon`, surrogate models, parts and wires in photos of drawn circuits |
| [jouleon-vcs](https://github.com/jouleon/jouleon-vcs) | `jouleon-vcs` | Git workspaces: commit, sync (smart HTTP, local folders), merge by meaning, branches, tags |
| [jouleon-ai](https://github.com/jouleon/jouleon-ai) | `jouleon-ai`, `jouleon-llm` | tools for AI assistant and MCP, LLM backends |
| [jouleon-mcp](https://github.com/jouleon/jouleon-mcp) | `jouleon-mcp` | MCP server (library; the binary is `jouleon mcp`) |
| [jouleon-python](https://github.com/jouleon/jouleon-python) | `jouleon-py` | Python package (PyO3 + maturin) and Python examples |
| [jouleon-app](https://github.com/jouleon/jouleon-app) | `jouleon-ffi` | Flutter app (desktop, Android, web demo), its Rust bridge, user guide, store texts, packaging scripts |

## Rust core

```bash
cargo test                       # all tests
cargo clippy --all-targets -- -D warnings
cargo run -p jouleon-cli -- components
cargo run -p jouleon-cli -- buck --v-in 48 --v-out 12 --i-out 20 --i-ripple 4 --f-sw 200e3 --t-ambient 40
```

### Building blocks in their own repositories (multi-repo split R3 #322, R4 #323)

The building blocks in the table above live in their own public repositories, each with its
history, CI through [jouleon-ci](https://github.com/jouleon/jouleon-ci), `scripts/check.sh` and
release-plz (tags `vX.Y.Z`, SemVer, `CHANGELOG.md`). This workspace pins them in
`[workspace.dependencies]` as `git` + `tag` + `version`; a repo with two crates (jouleon-io,
jouleon-ai) has one tag for both. `jouleon-python` is pinned under `[workspace.metadata.pins]`:
the release workflow builds the Python wheels from that tag.

- **A change only in a building block:** branch and PR in that repo; after the merge,
  release-plz opens a release PR, and its merge sets the tag. The workflow `bump.yml` here then
  opens the PR `bump/building-blocks` (on the `crate-released` dispatch, weekly, or by hand).
- **Pins stay consistent:** Cargo treats every Git tag as a source of its own, so a new tag of a
  lower building block has to be pinned by every repository above it (each then releases)
  before this workspace bumps it; otherwise two copies of the crate get linked.
  `scripts/pins.sh check-lock` (part of `scripts/check.sh` and CI) catches that, and
  `scripts/pins.sh table` prints the compatibility table for the release notes.
- **A change across repos:** `scripts/workspace.sh` clones the building block repos next to this
  one and adds a `[patch]` block to `.cargo/config.toml` here and in each clone, so everything
  builds from the local checkouts; `scripts/check-all.sh` runs every repo's `scripts/check.sh`,
  the test data check of the clones and this repo's gate. `scripts/workspace.sh --off` removes the
  blocks; never commit them or a `Cargo.lock` written while they are active. Same branch name in
  every repo, label `cross-repo`; the PRs merge bottom-up, and each upper PR switches to the new
  tag before its merge (strategy, section 7).
- **Shared test data:** the building block repos copy files of `tests/reference/` and
  `examples/` here into their `tests/shared/`; `scripts/test-data.sh --repo <clones>` (part of
  `check-all.sh`) checks them. jouleon-app also bundles the example projects
  (`app/assets/examples/`) and tests a copy of the issue form (`app/test/shared/bug_report.yml`);
  CI checks them in the pinned jouleon-app tag. Copies of jouleon-io test files (`tests/shared/jouleon-io/`) are
  checked against a jouleon-io checkout (`../jouleon-io` or `JOULEON_IO_DIR`; CI clones the
  pinned tag).

### Each crate on its own (multi-repo preparation)

Every crate builds, packages and tests from its own folder, so it can move into its own
repository ([multi-repo strategy](roadmap/multi-repo-strategy.md), R0 #319). Since R5 (#324)
every crate except `jouleon-cli` lives in its own repository; the rules still hold there:

- **No file outside the crate folder.** Test data that several crates use is a byte-identical
  copy below `crates/<crate>/tests/shared/`, mirroring the source: `examples/<path>` →
  `tests/shared/examples/<path>`, `tests/reference/<path>` → `tests/shared/reference/<path>`,
  `tests/<path>` of jouleon-io → `tests/shared/jouleon-io/<path>`.
  `scripts/test-data.sh` checks the copies (part of `scripts/check.sh` and CI),
  `scripts/test-data.sh --sync` refreshes them after a source changed, and
  `scripts/test-data.sh --add <crate> <source>...` adds a copy.
- **Exception: the umbrella crate `jouleon-cli`** reads `tests/reference` and `examples/projects`
  of the repository root (reference cases, example projects); those files belong to the
  umbrella repository.
- **Dependencies between Jouleon crates** go through `[workspace.dependencies]`; no crate uses a
  `path` dependency of its own, and no dev-dependency points to a higher layer.
- **API checks:** release-plz runs cargo-semver-checks in each building block repo before its
  release PR (the former `scripts/semver-check.sh` here had no library crate left after R4).
- **App:** the path of `jouleon-ffi` for Cargokit is in `app/rust_builder/ffi_crate_path` of
  jouleon-app (Linux, Windows, Android; the Apple podspecs follow at the Apple milestone).

## MCP server

```bash
cargo build --release -p jouleon-cli
```

Entry for Claude Desktop (`claude_desktop_config.json`) or Claude Code (`.mcp.json`):

```json
{
  "mcpServers": {
    "jouleon": { "command": "/path/to/target/release/jouleon", "args": ["mcp"] }
  }
}
```

The server is [jouleon-mcp](https://github.com/jouleon/jouleon-mcp) (stdio and HTTP), the tools come from
`jouleon_ai::tools`. Guide for users: [MCP-Server.md](wiki/MCP-Server.md).

The release packages of the program and the bundle for Claude Desktop come from
`.github/workflows/mcp-package.yml`; locally:

```bash
python3 scripts/package/mcp_bundle.py --version 0.0.0 --out /tmp/jouleon.mcpb --linux target/release/jouleon
python3 scripts/package/smoke_mcp.py /tmp/jouleon.mcpb      # creates and simulates a schematic
```

## Python

The bindings live in [jouleon-python](https://github.com/jouleon/jouleon-python). In a checkout of
it:

```bash
pip install maturin pytest
maturin develop --release && pytest
python -c "import jouleon; print(jouleon.buck_losses(v_in=48, v_out=12, i_out=20, i_ripple=4, f_sw=200e3, high_side='example-si-100v', low_side='example-si-100v', r_th_case_ambient=2.0)['total_w'])"
```

The package offers every tool from `jouleon_ai::tools` as a function with the same name and
the same arguments (`jouleon.tools()`, `jouleon.call(name, ...)`), see
its [README](https://github.com/jouleon/jouleon-python#readme).

Examples with Claude Code (MCP): [examples/README.md](../examples/README.md); Python scripts:
[jouleon-python/examples](https://github.com/jouleon/jouleon-python/tree/main/examples).

## Flutter app

The app and its bridge `jouleon-ffi` live in [jouleon-app](https://github.com/jouleon/jouleon-app)
since the multi-repo split R5 (#324); see its
[app/README.md](https://github.com/jouleon/jouleon-app/blob/main/app/README.md). The paths in
this section are paths of that repository. Its version is the product version (`version:` in
`app/pubspec.yaml`); a new version on its `main` is tagged `vX.Y.Z`, and this repo pins the tag
under `[workspace.metadata.pins]` in `Cargo.toml` (`bump.yml` proposes the bump).

### Web demo

Since v2.5.0 the project page also runs in the browser (Rust core as WebAssembly, entry point
`app/lib/main_web.dart`). Tools, build and browser test (in jouleon-app):

```bash
scripts/web/setup.sh --browser   # nightly, wasm-pack, wasm-bindgen-cli, frb codegen, Playwright
scripts/web/build.sh             # -> app/build/web
scripts/web/test.sh              # web = native (4 significant digits), UI, no third-party request
```

Details in [web-demo.md](https://github.com/jouleon/jouleon-app/blob/main/docs/web-demo.md).

### Desktop packages

The workflow `.github/workflows/release.yml` of this repo builds the desktop packages from the
pinned jouleon-app tag (a manual run can name another branch or tag of jouleon-app in the input
`app_ref`, for trial runs). It runs only on a
tag `v*` (e.g. `v0.1.0`) or by hand (Actions → Release → *Run workflow*), not on push or pull
request. Afterwards the packages are artifacts of the workflow run; for a tag it also attaches
them to a GitHub release: tags with a pre-release suffix (`v0.1.0-alpha`) are published
immediately as a pre-release, plain version tags (`v1.0.0`) as a **draft** that Lukas
publishes by hand.
The tag must match `version:` in `app/pubspec.yaml` of the pinned jouleon-app, otherwise the run aborts. A pre-release
suffix in the tag (`v0.1.0-alpha`, `v0.3.0-beta.1`) does not count here; the packages always
carry the pubspec version. Release notes are in `docs/releases/<tag>.md`.

Locally in a checkout of jouleon-app (each on the target operating system, prerequisites as in
`app/README.md`):

```bash
cd app && flutter pub get && flutter build linux --release && cd ..   # or windows
scripts/package/smoke-linux.sh          # Linux only: starts the app under xvfb-run (package xvfb)
scripts/package/package.sh linux        # or windows (Git Bash)
scripts/package/package.sh appimage     # Linux: downloads appimagetool (pinned, SHA-256 checked)
scripts/package/package.sh msi          # Windows (Git Bash): needs `dotnet tool install --global wix --version 5.0.2` and `wix extension add -g WixToolset.UI.wixext/5.0.2`
scripts/package/smoke-linux.sh app/build/dist/jouleon-<version>-linux-x64.AppImage 15
pwsh scripts/package/smoke-msi.ps1 -Msi app/build/dist/jouleon-<version>-windows-x64.msi   # installs, checks, uninstalls
```

The installer sources are `app/windows/packaging/jouleon.wxs` (WiX v5; the `UpgradeCode` must
never change) and `app/linux/packaging/jouleon.desktop`. WiX and appimagetool are build tools
only, nothing of them is linked into the app.

Result in `app/build/dist/`:

| Platform | File | Content |
|-----------|-------|--------|
| Linux | `jouleon-<version>-linux-x64.tar.gz` | bundle folder, start with `./Jouleon` (needs GTK 3) |
| Linux | `jouleon-<version>-linux-x64.AppImage` | one file with desktop entry and icon; `chmod +x`, then start (needs GTK 3 and FUSE, otherwise `--appimage-extract-and-run`) |
| Windows | `jouleon-<version>-windows-x64.zip` | folder with `Jouleon.exe` and `jouleon_ffi.dll` |
| Windows | `jouleon-<version>-windows-x64.msi` | per-user installer to `%LOCALAPPDATA%\Programs\Jouleon`, without administrator rights; Start menu entry, uninstall via *Apps & Features*; a newer version replaces the older one |

**macOS and iOS are dormant** (decision Lukas, 2026-11-30): They will be built and tested again
only after the finished desktop app (Windows, Linux) with milestone v4.0.0. CI and the release
workflow have no macOS jobs; the folders `app/macos`, `app/ios` and `package.sh macos` stay in
the repository but are not maintained.

The packages are **not signed** (decision Lukas, 2026-11-30: no paid certificate; signing or
Microsoft Store 2027 at the earliest): Windows SmartScreen warns on first start, the checksums
are in `SHA256SUMS` on the release. `release.yml` can optionally sign as soon as secrets are
set (see `docs/releasing.md`, section 5); without secrets the step is skipped.

## Working with several agents

Rules for coding agents are in [AGENTS.md](../AGENTS.md) (Claude Code reads them through
`CLAUDE.md`); every repository has its own `AGENTS.md` for its area. Roles, repositories, where
issues live, single-repo and cross-repo tasks: [docs/agents/README.md](agents/README.md).
Check before every handoff, in the repository you changed:

```bash
scripts/check.sh            # here: fmt, test data copies, pins, clippy, all tests incl. reference cases
scripts/check-all.sh        # cross-repo task: every repository against the local checkouts
```
