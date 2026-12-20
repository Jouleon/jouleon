#!/usr/bin/env bash
# Verification gate across all Jouleon repositories (multi-repo split R3 #322, R4 #323, R5 #324).
#
# Sets up the multi-repo workspace (scripts/workspace.sh: clones next to this repo, [patch] to
# the local checkouts), runs scripts/check.sh in every building block repo, checks their copies
# of shared test data against the sources here (scripts/test-data.sh --repo), and finally runs
# scripts/check.sh of this repo against the local checkouts. Arguments are passed on to this
# repo's scripts/check.sh (e.g. --deny).
#
# The repositories and their order come from scripts/workspace.sh --list (REPOS there).
# Leaves the [patch] blocks in place; scripts/workspace.sh --off removes them.
set -euo pipefail
cd "$(dirname "$0")/.."
parent=$(dirname "$(pwd)")

bash scripts/workspace.sh
mapfile -t repos < <(bash scripts/workspace.sh --list)

for r in "${repos[@]}"; do
  printf '\n######## %s\n' "$r"
  (cd "$parent/$r" && bash scripts/check.sh)
done

printf '\n######## shared test data in the building block repos\n'
dirs=()
for r in "${repos[@]}"; do dirs+=("$parent/$r"); done
bash scripts/test-data.sh --repo "${dirs[@]}"

printf '\n######## jouleon (umbrella)\n'
bash scripts/check.sh "$@"
echo; echo "check-all passed: ${repos[*]} jouleon"
