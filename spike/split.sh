#!/usr/bin/env bash
# Generate a per-concern patch series from the fork branch history.
#
#   fork repo:  main      = base branch (same base as 0000-fork-all.patch)
#               fork/all  = base + our commits
#   usage:      spike/split.sh [/srv/build/firefox]
#
# Writes spike/series/NNNN-<slug>.patch: one incremental diff per commit in
# fork/all (oldest first), each applying on top of the previous one. The
# consolidated 0000-fork-all.patch remains what CI applies; the series is for
# review, bisecting and conflict resolution during a rebase.
set -euo pipefail

FORK="${1:-/srv/build/firefox}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/series"

mkdir -p "$OUT"
rm -f "$OUT"/*.patch

mapfile -t commits < <(git -C "$FORK" rev-list --reverse main..fork/all)
if [ "${#commits[@]}" -eq 0 ]; then
  echo "no commits between main and fork/all in $FORK" >&2
  exit 1
fi

n=1
for c in "${commits[@]}"; do
  subject="$(git -C "$FORK" log -1 --format=%s "$c")"
  slug="$(printf '%s' "$subject" | tr '[:upper:]' '[:lower:]' \
    | sed 's/[^a-z0-9]\+/-/g; s/^-//; s/-$//' | cut -c1-52)"
  printf -v num '%04d' "$n"
  git -C "$FORK" diff --no-color "$c^" "$c" > "$OUT/$num-$slug.patch"
  n=$((n + 1))
done
echo "wrote $((n - 1)) patches to $OUT"
