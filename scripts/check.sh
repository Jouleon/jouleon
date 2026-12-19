#!/usr/bin/env bash
# Verification gate for humans and agents. Mirrors the Rust job in .github/workflows/ci.yml.
#
#   scripts/check.sh                     full gate: fmt, clippy -D warnings, all tests
#   scripts/check.sh --quick -p <crate>  fmt + tests for the named crates only (repeat -p)
#   scripts/check.sh --mobile            also type-check core/library/ffi for Android
#                                        (needs: rustup target add aarch64-linux-android and
#                                        the Android NDK in $ANDROID_NDK or $ANDROID_HOME/ndk,
#                                        because llama.cpp is built for Android since v1.1.0)
#                                        iOS is paused until the Apple milestone (v4.0.0).
#   scripts/check.sh --wasm              also type-check core/library/ffi for wasm32-unknown-unknown
#                                        (needs: rustup target add wasm32-unknown-unknown)
#   scripts/check.sh --deny              also run `cargo deny check` (licences, advisories, bans,
#                                        sources; needs: cargo install cargo-deny --locked)
#
# The full gate also mirrors the CI `python` job (clippy for jouleon-py, release build into the
# active venv, pytest) when a venv with maturin and pytest is active; otherwise it says so and
# skips it. Setup: see crates/jouleon-py/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."

quick=0
mobile=0
wasm=0
deny=0
pkgs=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) quick=1 ;;
    --mobile) mobile=1 ;;
    --wasm) wasm=1 ;;
    --deny) deny=1 ;;
    -p) shift; pkgs+=("-p" "$1") ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

step() { printf '\n==> %s\n' "$*"; }

step "cargo fmt --check"
cargo fmt --all --check

step "scripts/check-l10n.sh (German text outside the ARB files)"
bash scripts/check-l10n.sh

step "scripts/test-data.sh (copies of shared test data in the crates)"
bash scripts/test-data.sh

if [[ $quick -eq 1 ]]; then
  step "cargo test ${pkgs[*]:-(workspace)}"
  cargo test "${pkgs[@]}"
  echo; echo "quick check passed (run scripts/check.sh without --quick before handoff)"
  exit 0
fi

step "cargo clippy --all-targets -D warnings"
cargo clippy --all-targets -- -D warnings

# jouleon-llm on its own with both backends (CI: Linux rust job). The workspace build already
# compiles it with `local,cloud` through jouleon-ffi; this catches features it fails to declare.
# Needs CMake, a C++ compiler and libclang (llama.cpp).
step "cargo clippy -p jouleon-llm --features local,cloud -D warnings"
cargo clippy -p jouleon-llm --all-targets --features local,cloud -- -D warnings

# jouleon-io's optional `surrogate` feature (v2.13.0): the workspace test run has it on through
# jouleon-ai; lint its tests here and keep the build without it.
step "cargo clippy -p jouleon-io --features surrogate; cargo check -p jouleon-io"
cargo clippy -p jouleon-io --all-targets --features surrogate -- -D warnings
cargo check -p jouleon-io

step "cargo test"
# Debug build: reference cases marked "slow" are format-checked and reported as skipped.
cargo test

# Every active reference case, slow ones included, once, in release (P0-INT-03).
step "jouleon check tests/reference (release, includes slow cases)"
cargo run -q --release -p jouleon-cli -- check tests/reference

if [[ -n "${VIRTUAL_ENV:-}" ]] && command -v maturin >/dev/null 2>&1 \
  && python -c "import pytest" >/dev/null 2>&1; then
  step "cargo clippy -p jouleon-py -D warnings"
  cargo clippy -p jouleon-py -- -D warnings
  step "maturin develop --release + pytest (jouleon-py)"
  maturin develop --release -q -m crates/jouleon-py/Cargo.toml
  python -m pytest -q crates/jouleon-py/tests
else
  step "skipping jouleon-py pytest: no active venv with maturin and pytest (see crates/jouleon-py/README.md)"
fi

if [[ $mobile -eq 1 ]]; then
  # Same environment as the CI job: NDK clang for API 28 (the app's minSdk) for cc-rs and for
  # llama.cpp's CMake build.
  ndk=${ANDROID_NDK:-${ANDROID_NDK_HOME:-}}
  if [[ -z "$ndk" && -n "${ANDROID_HOME:-}" ]]; then
    ndk=$(ls -d "$ANDROID_HOME"/ndk/* 2>/dev/null | sort -V | tail -1)
  fi
  [[ -n "$ndk" ]] || { echo "--mobile: Android NDK not found (set ANDROID_NDK)" >&2; exit 1; }
  bin="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
  for t in aarch64-linux-android; do
    step "cargo check --target $t"
    env ANDROID_NDK="$ndk" ANDROID_API_LEVEL=28 \
      "CC_${t//-/_}=$bin/${t}28-clang" "CXX_${t//-/_}=$bin/${t}28-clang++" \
      "AR_${t//-/_}=$bin/llvm-ar" \
      cargo check --target "$t" -p jouleon-core -p jouleon-library -p jouleon-ffi -p jouleon-surrogate
  done
fi

if [[ $wasm -eq 1 ]]; then
  step "cargo check --target wasm32-unknown-unknown"
  cargo check --target wasm32-unknown-unknown -p jouleon-core -p jouleon-library -p jouleon-ffi -p jouleon-surrogate
fi

if [[ $deny -eq 1 ]]; then
  step "cargo deny check"
  cargo deny check
fi

echo; echo "all checks passed"
