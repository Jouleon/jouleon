#!/usr/bin/env bash
# Copies of shared test data inside the crates (multi-repo split R0, issue #319).
#
# A crate reads no file outside its own folder, so that it builds, packages and tests on its own
# once it lives in its own repository. Test data that more than one crate uses therefore exists
# as a byte-identical copy below `crates/<crate>/tests/shared/`, mirroring the source path:
#
#   crates/<crate>/tests/shared/examples/<path>    is a copy of  examples/<path>
#   crates/<crate>/tests/shared/reference/<path>   is a copy of  tests/reference/<path>
#   crates/<crate>/tests/shared/jouleon-io/<path>  is a copy of  tests/<path> of the repo jouleon-io
#                                                  (since R4, #323: ../jouleon-io next to this repo,
#                                                  or JOULEON_IO_DIR; without that checkout these
#                                                  copies are skipped with a note)
#
# Usage:
#   scripts/test-data.sh           check that every copy equals its source (exit 1 if not)
#   scripts/test-data.sh --sync    overwrite every copy with its source
#   scripts/test-data.sh --add <crate> <source>...   copy <source> (path from the repo root,
#                                  below examples/ or tests/reference/, or below tests/ of the
#                                  jouleon-io checkout) into <crate>
#   scripts/test-data.sh --repo <dir>...  check (or with --sync first: overwrite) the copies in
#                                  <dir>/tests/shared/ of building block repos cloned next to
#                                  this one (since R3 #322 and R4 #323); used by
#                                  scripts/check-all.sh
#
# `scripts/check.sh` runs the check. After the split the sources live in other repositories
# and the umbrella's `scripts/check-all.sh` runs this check across the cloned repositories.
set -euo pipefail
cd "$(dirname "$0")/.."
io_dir=${JOULEON_IO_DIR:-../jouleon-io}
io_dir=${io_dir%/}

source_of() { # copy path -> source path
  local rel=${1#*tests/shared/}
  case $rel in
    examples/*) echo "examples/${rel#examples/}" ;;
    reference/*) echo "tests/reference/${rel#reference/}" ;;
    jouleon-io/*) echo "$io_dir/tests/${rel#jouleon-io/}" ;;
    *) echo "unknown copy: $1" >&2; return 1 ;;
  esac
}

copy_of() { # crate, source path -> copy path
  case $2 in
    examples/*) echo "crates/$1/tests/shared/$2" ;;
    tests/reference/*) echo "crates/$1/tests/shared/reference/${2#tests/reference/}" ;;
    "$io_dir"/tests/*) echo "crates/$1/tests/shared/jouleon-io/${2#"$io_dir"/tests/}" ;;
    *) echo "not a shared source: $2" >&2; return 1 ;;
  esac
}

case ${1:-} in
  --add)
    crate=$2; shift 2
    for src in "$@"; do
      dst=$(copy_of "$crate" "$src")
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "$src -> $dst"
    done
    exit 0 ;;
  --sync | "" | --repo) ;;
  *) echo "usage: $0 [--sync] [--repo <dir>...] | --add <crate> <source>..." >&2; exit 2 ;;
esac

mode=${1:-}
roots=(crates/*/tests/shared)
if [[ $mode == --sync && ${2:-} == --repo ]]; then shift; fi
if [[ ${1:-} == --repo ]]; then
  shift
  roots=()
  for dir in "$@"; do roots+=("$dir/tests/shared"); done
fi

status=0
n=0
skipped=0
while IFS= read -r -d '' copy; do
  src=$(source_of "$copy")
  if [[ $src == "$io_dir"/* && ! -d $io_dir ]]; then
    skipped=$((skipped + 1))
    continue
  fi
  n=$((n + 1))
  if [[ ! -f $src ]]; then
    echo "test data: $copy has no source $src" >&2
    status=1
  elif ! cmp -s "$src" "$copy"; then
    if [[ $mode == --sync ]]; then
      cp "$src" "$copy"
      echo "updated $copy"
    else
      echo "test data: $copy differs from $src (scripts/test-data.sh --sync)" >&2
      status=1
    fi
  fi
done < <(find "${roots[@]}" -type f -print0 2>/dev/null)
[[ $status == 0 ]] && echo "test data: $n copies match their sources"
if [[ $skipped -gt 0 ]]; then
  echo "test data: $skipped copies of jouleon-io test files skipped (no checkout at $io_dir;" \
    "scripts/check-all.sh clones it)"
fi
exit $status
