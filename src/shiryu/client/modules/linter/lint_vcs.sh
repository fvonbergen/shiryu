#!/usr/bin/env bash
# Check the commit messages and authors of a commit range.
# Arguments: commit scope, base branch and whether to suggest fixes.
# Environment: LINT_COMMAND and FIX_COMMAND, the commit-check commands.
# shellcheck disable=SC2086 # The commands are split into words on purpose.
set -euo pipefail

COMMIT_SCOPE="${1:-last}"
BASE_BRANCH="${2:-main}"
FIX="${3:-false}"

case "$COMMIT_SCOPE" in
last)
  # Only the most recent commit (handles single-commit repos safely)
  if git rev-parse --verify HEAD~1 >/dev/null 2>&1; then
    RANGE="HEAD~1..HEAD"
  else
    RANGE="HEAD"
  fi
  ;;
branch)
  # Commits from HEAD back to the nearest reachable version tag (e.g., v1.2.3)
  # vX.Y.Z excluding prereleases/suffixes like -rc1 or +build
  LATEST_TAG="$(
    git describe --tags --abbrev=0 \
      --match 'v[0-9]*.[0-9]*.[0-9]*' \
      --exclude '*-*' \
      --exclude '*+*' \
      HEAD 2>/dev/null || true
  )"
  if [ -n "$LATEST_TAG" ]; then
    RANGE="${LATEST_TAG}..HEAD"
  else
    RANGE="HEAD"
  fi
  ;;
base)
  # Commits on HEAD against BASE_BRANCH
  if ! git rev-parse --verify "$BASE_BRANCH" >/dev/null 2>&1; then
    echo "Error: base branch '$BASE_BRANCH' does not exist in repository." >&2
    exit 1
  fi
  RANGE="${BASE_BRANCH}..HEAD"
  ;;
*)
  echo "Error: invalid COMMIT_SCOPE '$COMMIT_SCOPE' ('last', 'branch', 'base')." >&2
  exit 1
  ;;
esac

COMMITS="$(git rev-list --no-merges "$RANGE")"

if [ -z "$COMMITS" ]; then
  echo "No commits found for scope '$COMMIT_SCOPE' (range: $RANGE)."
  exit 0
fi

tmp_msg="$(mktemp)"
trap 'rm -f "$tmp_msg"' EXIT

status=0
echo "Checking commits for scope='$COMMIT_SCOPE' (range='$RANGE'):"
for sha in $COMMITS; do
  if ! $LINT_COMMAND --rev "$sha"; then
    msg="$(git log -1 --format=%B "$sha")"
    printf '  -> %s\n%s\n' "$sha" "$msg"

    if [ "$FIX" = "true" ]; then
      printf '%s' "$msg" >"$tmp_msg"
      if $FIX_COMMAND "$tmp_msg"; then
        printf '  [suggested fix for %s]\n%s\n' "$sha" "$(cat "$tmp_msg")"
      else
        printf '  [auto-fix failed for %s]\n' "$sha" >&2
        status=1
      fi
    else
      status=1
    fi
  fi
done

exit $status
