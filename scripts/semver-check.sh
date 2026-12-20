#!/usr/bin/env bash
# API compatibility of the Jouleon library crates (multi-repo split R0, issue #319).
#
# Compares the public API of every published library crate with a baseline and fails when a
# change needs a bigger version bump than the one in Cargo.toml (cargo-semver-checks, MIT OR
# Apache-2.0, a tool only; not linked into Jouleon). Until the split all crates share the
# workspace version 2.x and the 2.x minors were not checked; from 3.0.0 on each crate follows
# SemVer on its own and this check runs in the CI of every building block repository
# (docs/roadmap/multi-repo-strategy.md, section 3.1).
#
# jouleon-core, jouleon-fem2d and jouleon-library live in their own repositories since R3 (#322);
# release-plz runs cargo-semver-checks there before every release PR.
#
# Usage:
#   scripts/semver-check.sh               baseline = the newest release tag v* (git describe)
#   scripts/semver-check.sh <git-rev>     baseline = any git revision, e.g. origin/main
#
# Needs: cargo install cargo-semver-checks --locked
# jouleon-ffi (app bridge), jouleon-cli (binary) and jouleon-py (Python module) have no Rust API
# for other crates and are not checked.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v cargo-semver-checks >/dev/null 2>&1; then
  echo "cargo-semver-checks is missing: cargo install cargo-semver-checks --locked" >&2
  exit 2
fi

baseline=${1:-$(git describe --tags --abbrev=0 --match 'v*')}
echo "semver baseline: $baseline"

status=0
cargo semver-checks check-release --baseline-rev "$baseline" \
  -p jouleon-io -p jouleon-surrogate \
  -p jouleon-ai -p jouleon-mcp || status=1
# jouleon-llm: only the backends `local` and `cloud`; its GPU features (`vulkan`, ...) need an
# SDK and add no API.
cargo semver-checks check-release --baseline-rev "$baseline" -p jouleon-llm \
  --only-explicit-features --features local,cloud || status=1
exit $status
