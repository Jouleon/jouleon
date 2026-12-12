#!/usr/bin/env bash
# Creates or updates the GitHub milestones listed in docs/roadmap/milestones.json and assigns
# the listed issues to them. Milestones are matched by title or by one of the optional
# `former_titles` (a renamed milestone keeps its number and gets the new title); milestones that
# are not in the file are left alone (nothing is deleted). Needs `gh` and `jq`, GH_TOKEN with
# issues:write and GH_REPO=owner/name.
#
#   scripts/roadmap/sync-milestones.sh [path/to/milestones.json]
set -euo pipefail
cd "$(dirname "$0")/../.."
file=${1:-docs/roadmap/milestones.json}
: "${GH_REPO:?set GH_REPO=owner/name}"

existing=$(gh api --paginate "repos/$GH_REPO/milestones?state=all&per_page=100" | jq -s 'add // []')

jq -c '.milestones[]' "$file" | while read -r m; do
  title=$(jq -r '.title' <<<"$m")
  # Noon UTC so the due date shows the same day in every time zone. A milestone without a date
  # (e.g. an on-hold one) leaves `due_on` out: the API refuses `null` there (HTTP 422).
  body=$(jq -c '{title, description, state} + (if .due_on then {due_on: (.due_on + "T12:00:00Z")} else {} end)' <<<"$m")
  names=$(jq -c '[.title] + (.former_titles // [])' <<<"$m")
  number=$(jq -r --argjson n "$names" '.[] | select(.title as $t | $n | index($t)) | .number' <<<"$existing" | head -n1)
  if [[ -n "$number" ]]; then
    gh api -X PATCH "repos/$GH_REPO/milestones/$number" --input - <<<"$body" >/dev/null
    echo "updated  #$number $title"
  else
    number=$(gh api -X POST "repos/$GH_REPO/milestones" --input - <<<"$body" | jq -r '.number')
    echo "created  #$number $title"
  fi
  for issue in $(jq -r '.issues[]' <<<"$m"); do
    gh api -X PATCH "repos/$GH_REPO/issues/$issue" -F "milestone=$number" </dev/null >/dev/null
    echo "         issue #$issue -> $title"
  done
done
