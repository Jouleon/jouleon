# CI gates (role `integrator`)

What must be green before a PR merges, and what the integrator does with contract files.

## Gates on every PR (`.github/workflows/ci.yml`)

To save Actions budget (Windows minutes cost a multiple of Linux minutes), a pull request runs
only the Linux jobs: Rust tests on `ubuntu-latest` and the Linux-only gates below. Pushes to `main`, manual runs (`workflow_dispatch`) and PRs with the label `ci:full` also
run the Windows tests. macOS and iOS jobs are switched off until the desktop application is
finished (Lukas, 2026-11-30; they return with the Apple milestone v4.0.0). A newer push to a PR cancels
its running jobs. Add `ci:full` to a PR that touches platform-specific code (paths, processes,
sockets); a regression found on `main` is fixed in a follow-up PR.

Since the multi-repo split (R3–R5) each building block repo and the app repo jouleon-app run
their own gates through the shared workflows of `jouleon/jouleon-ci`. The app's gates (Flutter
analyze/test/build linux with the bridge codegen check, Android type check and APK build, WASM
check with the web demo build and browser test, Windows in full CI) are in jouleon-app's
`.github/workflows/ci.yml`; they are listed below the table for reference.

| Gate | Command | Blocks merge |
|------|---------|--------------|
| Format | `cargo fmt --all --check` | yes |
| Pins (Linux) | `scripts/pins.sh check-lock`: every building block resolves to its pinned tag, none from two sources (R6 #325) | yes |
| Lint | `cargo clippy --all-targets -- -D warnings` | yes |
| Shared test data (Linux) | `scripts/test-data.sh` with the pinned jouleon-io tag cloned (`JOULEON_IO_DIR`), and `--repo` on the pinned jouleon-app tag (its example projects, issue form and jouleon-ffi test data) | yes |
| Tests (Linux; Windows in full CI) | `cargo test` (unit, verification and reference cases; slow reference cases are format-checked and skipped) | yes |
| Reference cases, release (Linux; Windows in full CI) | `cargo run --release -p jouleon-cli -- check tests/reference` (every active case, slow ones included) | yes |
| MSRV | `cargo +1.95 check --locked --all-targets` (whole workspace with the pinned building blocks; `rust-version = "1.95"`, set by burn 0.22 in jouleon-surrogate) | yes |
| Licences, advisories, bans, sources | `cargo deny check` (config in `deny.toml`) | yes |

Gates of jouleon-app (its own CI):

| Gate | Command | Blocks merge there |
|------|---------|--------------|
| Rust (jouleon-ci `rust.yml`) | fmt, `scripts/check-l10n.sh`, clippy `-D warnings`, `cargo test` of jouleon-ffi | yes |
| Mobile type check | `cargo check --target aarch64-linux-android -p jouleon-ffi` (builds llama.cpp with the NDK, API 28) | yes |
| WASM and web demo | `cargo check --target wasm32-unknown-unknown -p jouleon-ffi`, `scripts/web/build.sh`, browser test (Chromium, Firefox) | yes |
| Flutter app (Linux) | versions agree (`scripts/package/version.sh`), `flutter analyze`, `flutter test`, `flutter build linux` in `app/` (Flutter 3.50.1), then `flutter_rust_bridge_codegen generate` 2.13.0 must leave no diff | yes |
| MSRV, cargo-deny | as above | yes |

**llama.cpp in CI (P6-INT-01).** `jouleon-ffi` enables `jouleon-llm` with `local,cloud` on
desktop targets and Android (`cloud` only on iOS; Android links libc++ statically through
`android-static-stdcxx`, V11-AND-01), so every job that builds the workspace or the app
compiles llama.cpp (vendored by `llama-cpp-sys-2`): it needs CMake, a C++ compiler and libclang
(bindgen). ubuntu-latest has them; on Windows the jobs point `LIBCLANG_PATH` at
the preinstalled LLVM. Feature unification means `cargo clippy`/`cargo test` on the workspace
build `jouleon-llm` with both backends; its own lint and tests (tiny GGUF model) run in the CI of
the repo jouleon-ai. CI sets `LLAMA_LIB_PROFILE=Release` (no C++ debug info, about 1.3 GB
less per llama.cpp build tree in the rust-cache). The Android check builds `ring` (rustls) and llama.cpp with the
NDK compilers the job sets (`ANDROID_NDK`, `ANDROID_API_LEVEL=28`).

**Android app (full CI only, V11-INT-01).** On `main`, manual runs and PRs labelled `ci:full`
the job `android-app` runs `flutter build apk --release --target-platform android-arm64` and
`scripts/package/check-android.sh` (every ABI has `libjouleon_ffi.so`, which needs only libraries
Android ships). Pull requests keep only the cheaper mobile type check.

`scripts/check.sh` runs the first five locally with the same flags; `--deny` adds the matching
optional gate (in jouleon-app, `scripts/check.sh --mobile --wasm --deny` adds the mobile, web and
deny gates). When a venv with maturin and pytest is active, the full
gate also runs the Python gate (`maturin develop --release` into that venv, then pytest) and
otherwise prints that it skipped it. Slow reference cases (`"slow": true`) run only in the
release `jouleon check` step, see
[reference-cases.md](reference-cases.md#slow-cases); no active case is dropped from CI.

**Licence allow-list** (`deny.toml`): MIT, Apache-2.0 (also WITH LLVM-exception), BSD-2/3-Clause,
ISC, Zlib, Unicode-3.0. Anything else fails, in particular GPL, LGPL, AGPL and MPL. An SPDX
`OR` expression passes when one option is allowed (e.g. `MIT OR Apache-2.0 OR LGPL-2.1-or-later`).
Extending the list is a contract change with a reason in the PR. Jouleon's own crates are
AGPL-3.0-or-later (dual licence, see `LICENSING.md`); `deny.toml` allows that licence only for
them through per-crate `exceptions`, never for dependencies.

## Planned gates (integrator adds them when the matching phase starts)

| Gate | When | Note |
|------|------|------|
| Nightly `cargo test -- --ignored` | first slow test | slow verification, FEM convergence studies, benchmarks |

## Release workflow (`.github/workflows/release.yml`)

Runs on `v*` tags and by hand, never on PRs. The desktop, Android and web packages are built from
jouleon-app at the tag pinned in `Cargo.toml` (`[workspace.metadata.pins]`; job `app`, a manual
run may name another ref in the input `app_ref`), so the `scripts/package/` and `scripts/web/`
paths below are paths of jouleon-app. Besides these packages it builds one abi3
wheel (`cp315-abi3`) per platform with `PyO3/maturin-action`: Linux x86_64 (manylinux), Windows
x86_64 (macOS universal2 is paused with the other Apple builds). The wheel is built from the jouleon-python tag pinned in
`Cargo.toml` (`[workspace.metadata.pins]`) with its package version set to the release version,
is installed and passes that repo's `pytest tests` on its runner, and is attached to the draft release. Nothing is
uploaded to PyPI.

Package checks in the release run (V1-INT-01): the Linux job starts the bundle and the AppImage
under xvfb and checks the AppImage's desktop entry, icons and launcher
(`scripts/package/check-appimage.sh`). The Windows job signs the unsigned `.exe`/`.dll` of the
build and the MSI (Azure Artifact Signing, PFX fallback, or unsigned with a notice when no
secrets are set; a half-configured set fails), verifies every signature with
`signtool verify /pa`, and runs `scripts/package/smoke-msi.ps1`: per-user package flags, licence
and install-folder dialogs, silent install into the default and into a chosen folder, clean
uninstall. The Android job (V11-INT-01) builds the AAB (Google Play) and a universal APK,
signed with the upload key from the secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` (debug key with a notice when none is set; a partial
set fails), runs `scripts/package/check-android.sh` on both and prints the signing certificate.
The release job adds a `SHA256SUMS` file over all packages. Signing is optional
(v1.0.0 ships unsigned, Lukas 2026-11-30). Secrets, variables and the release checklist:
[docs/releasing.md](../../releasing.md).

## Integrator duties

1. **Contract files.** Review every change to the files listed in `AGENTS.md`. Workspace
   `Cargo.toml` members, `Cargo.lock` regeneration and CI changes are done by the integrator or
   explicitly named in a task.
2. **Merge order.** When two ready PRs touch the same crate, merge the one lower in the dependency
   graph first and ask the other to rebase. API-change tasks go before tasks that use the new API.
3. **Flaky tests.** A test that fails intermittently is a bug: open a task, don't re-run until green.
4. **Keep `docs/agents/` current.** When a convention changes in practice, update the docs in the
   same PR or a follow-up.
5. **Never merge yourself.** Lukas merges. The integrator approves and reports what is ready.
