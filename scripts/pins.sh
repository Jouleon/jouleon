#!/usr/bin/env bash
# Pins of the Jouleon repositories in this workspace (multi-repo split, R6 #325).
#
# The building blocks are pinned in Cargo.toml as `git` + `tag` + `version`
# ([workspace.dependencies]; jouleon-python and jouleon-app under [workspace.metadata.pins]).
#
#   scripts/pins.sh table               print the compatibility table of this state (Markdown):
#                                       product version -> repository tags. It goes into the
#                                       release notes docs/releases/<tag>.md (docs/releasing.md).
#   scripts/pins.sh check-notes <file>  fail if <file> does not contain that table line by line
#                                       (release.yml runs it for every tag from v3.0.0 on)
#   scripts/pins.sh check-lock          fail if Cargo.lock does not resolve every pinned crate to
#                                       exactly its pinned tag (also: no Git source at all, i.e. a
#                                       lock written while scripts/workspace.sh was active), or
#                                       holds a Jouleon crate from two sources (part of
#                                       scripts/check.sh and CI)
#
# Why check-lock: Cargo treats every Git ref as a source of its own. If jouleon-io pins
# jouleon-core v3.0.0 and this workspace pins jouleon-core v3.1.0, the build links two different
# jouleon-core crates. A [patch] cannot merge them ("patches must point to different sources"), so
# a new tag of a lower repo has to reach every repo above it first (docs/agents/README.md,
# "Cross-repo tasks").
set -euo pipefail
cd "$(dirname "$0")/.."

# Lines "crate repo tag" of every pin, in the order of Cargo.toml.
pins() {
  sed -nE 's#^([a-z0-9-]+) = \{ git = "https://github.com/jouleon/([a-z0-9-]+)", tag = "([^"]+)".*#\1 \2 \3#p' Cargo.toml
}

product_version() {
  awk '/^\[workspace.package\]/{p=1; next} /^\[/{p=0} p && $1=="version"{gsub(/"/,"",$3); print $3; exit}' Cargo.toml
}

table() {
  local version
  version=$(product_version)
  echo "| Repository | Crates | Tag |"
  echo "|---|---|---|"
  echo "| [jouleon](https://github.com/jouleon/jouleon) (this release) | \`jouleon-cli\` | \`v$version\` |"
  # One row per repository, in pin order; a repo with two crates lists both.
  local repos=() repo
  while read -r _ repo _; do
    [[ " ${repos[*]} " == *" $repo "* ]] || repos+=("$repo")
  done < <(pins)
  for repo in "${repos[@]}"; do
    local crates tag
    crates=$(pins | awk -v r="$repo" '$2==r{printf "%s`%s`", (n++ ? ", " : ""), $1}')
    tag=$(pins | awk -v r="$repo" '$2==r{print $3; exit}')
    case $repo in
      jouleon-python) crates='`jouleon-py` (Python wheels)' ;;
      jouleon-app) crates='Flutter app, `jouleon-ffi`' ;;
    esac
    echo "| [$repo](https://github.com/jouleon/$repo/tree/$tag) | $crates | \`$tag\` |"
  done
}

check_notes() {
  local notes=$1 missing=0 line
  [[ -f $notes ]] || { echo "pins.sh: $notes not found" >&2; exit 1; }
  while IFS= read -r line; do
    if ! grep -qxF -- "$line" "$notes"; then
      echo "pins.sh: $notes lacks the compatibility table line: $line" >&2
      missing=1
    fi
  done < <(table)
  if [[ $missing -ne 0 ]]; then
    echo "pins.sh: paste the output of 'scripts/pins.sh table' into $notes (section Compatibility)" >&2
    exit 1
  fi
  echo "compatibility table in $notes matches Cargo.toml"
}

check_lock() {
  local bad=0 crate repo tag sources
  # Every crate pinned as a Cargo dependency resolves to exactly its pin.
  while read -r crate repo tag; do
    # One line per package entry of the crate: its source, or "none" (a local path, as written
    # while the [patch] blocks of scripts/workspace.sh were active).
    sources=$(awk -v n="$crate" '
      $1=="[[package]]" { if (f) print "none"; f=0 }
      $1=="name" && $3=="\""n"\"" { f=1 }
      f && $1=="source" { print $3; f=0 }
      END { if (f) print "none" }' Cargo.lock | tr -d '"')
    [[ -n $sources ]] || continue # a pin under [workspace.metadata.pins] or a crate not in the lock
    if grep -qx none <<<"$sources"; then
      echo "pins.sh: $crate has no Git source in Cargo.lock (written while scripts/workspace.sh was active?" >&2
      echo "         run scripts/workspace.sh --off and git checkout Cargo.lock, or cargo update -p $crate)" >&2
      bad=1
    elif [[ $(wc -l <<<"$sources") -ne 1 ]]; then
      echo "pins.sh: $crate comes from more than one source:" >&2
      sed 's/^/  /' <<<"$sources" >&2
      bad=1
    elif [[ $sources != "git+https://github.com/jouleon/$repo?tag=$tag#"* ]]; then
      echo "pins.sh: $crate resolves to $sources, but Cargo.toml pins $repo $tag" >&2
      bad=1
    fi
  done < <(pins)
  # No Jouleon crate (pinned or not) from two sources, e.g. a building block that still pins an
  # older tag of a lower one.
  local dups
  dups=$(awk '$1=="name" && $3 ~ /^"jouleon-/{print $3}' Cargo.lock | sort | uniq -d | tr -d '"')
  for crate in $dups; do
    if ! pins | awk '{print $1}' | grep -qx "$crate"; then
      echo "pins.sh: $crate is in Cargo.lock more than once" >&2
      bad=1
    fi
  done
  if [[ $bad -ne 0 ]]; then
    echo "pins.sh: a new tag reaches this workspace only after every repo above it pins it" >&2
    echo "         (docs/agents/README.md, \"Cross-repo tasks\"); 'cargo tree -i <crate>' shows who pins what" >&2
    exit 1
  fi
  echo "Cargo.lock resolves every pin to its tag, no Jouleon crate twice"
}

case ${1:-} in
  table) table ;;
  check-notes) [[ $# -eq 2 ]] || { echo "usage: $0 check-notes <file>" >&2; exit 2; }; check_notes "$2" ;;
  check-lock) check_lock ;;
  *) echo "usage: $0 table | check-notes <file> | check-lock" >&2; exit 2 ;;
esac
