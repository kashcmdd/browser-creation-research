#!/usr/bin/env bash
# Regenerate spike/0000-fork-all.patch from the fork repo's branches.
#
#   fork repo:  main      = pristine release base (240969af59...)
#               fork/all  = base + our commits
#   usage:      spike/regen.sh [/srv/build/firefox]
#
# After regenerating, verify against a clean tree (e.g. /tmp/opencode/rel-min)
# with: git apply --check spike/0000-fork-all.patch
set -euo pipefail

FORK="${1:-/srv/build/firefox}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/0000-fork-all.patch"

git -C "$FORK" diff main fork/all > "$OUT"
echo "wrote $OUT ($(wc -l < "$OUT") lines)"
echo "verify: (cd <clean-release-tree> && git apply --check $OUT)"
