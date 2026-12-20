#!/usr/bin/env bash
# Work across several Jouleon repositories at once (multi-repo split R3, #322).
#
# The building blocks that left this repository live in their own public repos of the
# organisation jouleon, and this workspace pins them to Git tags (Cargo.toml,
# [workspace.dependencies]). For a change that spans repos, this script clones them next to this
# repo and adds a [patch] block to .cargo/config.toml here and in every clone, so Cargo builds
# the local checkouts instead of the tags (docs/roadmap/multi-repo-strategy.md, section 4.5).
# Git submodules are deliberately not used.
#
#   scripts/workspace.sh            clone missing repos next to this one (../jouleon-core, ...),
#                                   write the [patch] blocks
#   scripts/workspace.sh --off      remove the [patch] blocks again (back to the pinned tags)
#   scripts/workspace.sh --list     print the building block repos, one per line
#
# The block sits between "# BEGIN scripts/workspace.sh" and "# END scripts/workspace.sh" and must
# not be committed; neither must a Cargo.lock written while it is active (it has no Git source
# for the patched crates). Run --off before committing Cargo.toml or Cargo.lock changes.
set -euo pipefail
cd "$(dirname "$0")/.."

# Building blocks in dependency order (lower layers first). Add a repo here when it moves out.
REPOS=(jouleon-core jouleon-fem2d jouleon-library)
ORG_URL=https://github.com/jouleon

umbrella=$(pwd)
parent=$(dirname "$umbrella")
begin="# BEGIN scripts/workspace.sh"
end="# END scripts/workspace.sh"

strip_block() { # file
  [[ -f $1 ]] || return 0
  awk -v b="$begin" -v e="$end" '$0==b{skip=1; next} $0==e{skip=0; next} !skip' "$1" >"$1.tmp"
  mv "$1.tmp" "$1"
}

write_block() { # repo dir (the umbrella or a clone)
  local cfg=$1/.cargo/config.toml
  mkdir -p "$1/.cargo"
  strip_block "$cfg"
  {
    echo "$begin"
    for r in "${REPOS[@]}"; do
      [[ $1 == "$parent/$r" ]] && continue
      echo "[patch.\"$ORG_URL/$r\"]"
      echo "$r = { path = \"$parent/$r\" }"
    done
    echo "$end"
  } >>"$cfg"
}

case ${1:-} in
  --list) printf '%s\n' "${REPOS[@]}"; exit 0 ;;
  --off)
    strip_block "$umbrella/.cargo/config.toml"
    for r in "${REPOS[@]}"; do strip_block "$parent/$r/.cargo/config.toml"; done
    echo "workspace: [patch] blocks removed, Cargo uses the pinned tags"
    exit 0 ;;
  "") ;;
  *) echo "usage: $0 [--off | --list]" >&2; exit 2 ;;
esac

for r in "${REPOS[@]}"; do
  if [[ ! -d $parent/$r/.git ]]; then
    git clone "$ORG_URL/$r.git" "$parent/$r"
  fi
done
write_block "$umbrella"
for r in "${REPOS[@]}"; do write_block "$parent/$r"; done
echo "workspace: ${REPOS[*]} next to $(basename "$umbrella") in $parent are patched in"
echo "(scripts/workspace.sh --off before committing Cargo.toml or Cargo.lock)"
