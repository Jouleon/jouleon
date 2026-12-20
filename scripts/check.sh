#!/usr/bin/env bash
# Verification gate for humans and agents. Mirrors the Rust job in .github/workflows/ci.yml.
#
#   scripts/check.sh                     full gate: fmt, clippy -D warnings, all tests
#   scripts/check.sh --quick -p <crate>  fmt + tests for the named crates only (repeat -p)
#   scripts/check.sh --deny              also run `cargo deny check` (licences, advisories, bans,
#                                        sources; needs: cargo install cargo-deny --locked)
#
# The building blocks (core, fem2d, library, io, ai, mcp, python) and the app (jouleon-app: Flutter,
# jouleon-ffi, Android and web build checks) have their own gates in their repos;
# scripts/check-all.sh runs all of them against local checkouts.
set -euo pipefail
cd "$(dirname "$0")/.."

quick=0
deny=0
pkgs=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) quick=1 ;;
    --deny) deny=1 ;;
    -p) shift; pkgs+=("-p" "$1") ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

step() { printf '\n==> %s\n' "$*"; }

step "cargo fmt --check"
cargo fmt --all --check

step "scripts/test-data.sh (copies of shared test data in the crates)"
bash scripts/test-data.sh

# With the [patch] blocks of scripts/workspace.sh active (scripts/check-all.sh), Cargo builds the
# local checkouts and rewrites Cargo.lock without Git sources; the pins are checked once they are
# off again (and always in CI).
if grep -qs '^# BEGIN scripts/workspace.sh' .cargo/config.toml; then
  step "scripts/pins.sh check-lock skipped: scripts/workspace.sh is active (local checkouts)"
else
  step "scripts/pins.sh check-lock (every building block at its pinned tag, none twice)"
  bash scripts/pins.sh check-lock
fi

if [[ $quick -eq 1 ]]; then
  step "cargo test ${pkgs[*]:-(workspace)}"
  cargo test "${pkgs[@]}"
  echo; echo "quick check passed (run scripts/check.sh without --quick before handoff)"
  exit 0
fi

step "cargo clippy --all-targets -D warnings"
cargo clippy --all-targets -- -D warnings

step "cargo test"
# Debug build: reference cases marked "slow" are format-checked and reported as skipped.
cargo test

# Every active reference case, slow ones included, once, in release (P0-INT-03).
step "jouleon check tests/reference (release, includes slow cases)"
cargo run -q --release -p jouleon-cli -- check tests/reference

if [[ $deny -eq 1 ]]; then
  step "cargo deny check"
  cargo deny check
fi

echo; echo "all checks passed"
