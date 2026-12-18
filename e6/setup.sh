#!/usr/bin/env bash
# E6: build the fork on Windows.
#
# Run this from a MozillaBuild shell (start-shell.bat), not cmd or PowerShell.
# It clones the mirror, applies the consolidated fork patch, bootstraps, builds
# and launches. Stop at the first failure and paste the output into e6/report.md.
#
#   cd /c/build
#   bash /path/to/e6/setup.sh
#
set -euo pipefail

SRC=/c/build/firefox
OBJ=/c/build/obj
# Pin the base exactly like CI does; the mirror moves and the patch will not apply.
BASE=a032356c115b51a4e98c62fa6dbb313abd4700f5
PATCH_DIR="${PATCH_DIR:-/c/build/patches}"
PATCH="$PATCH_DIR/0000-fork-all.patch"

step() { printf '\n=== %s ===\n' "$1"; }
fail() { printf '\nFAILED: %s\n' "$1" >&2; exit 1; }

step "environment"
uname -s || fail "not a POSIX shell; run inside MozillaBuild"
command -v python3 >/dev/null || command -v python >/dev/null || fail "python missing"
[ -f "$PATCH" ] || fail "patch not found at $PATCH (copy spike/0000-fork-all.patch there)"

step "disk"
df -h /c 2>/dev/null | tail -1 || true
echo "need roughly 60 GB free on C: for source + obj"

step "source"
if [ ! -d "$SRC/.git" ]; then
  start=$(date +%s)
  git clone --depth 1 https://github.com/mozilla-firefox/firefox "$SRC"
  git -C "$SRC" fetch --depth 1 origin "$BASE"
  git -C "$SRC" checkout -f "$BASE"
  echo "clone_seconds=$(( $(date +%s) - start ))"
  du -sh "$SRC"
else
  echo "source already present; syncing to BASE"
  git fetch --depth 1 origin "$BASE"
  git checkout -f "$BASE"
  git reset --hard "$BASE"
  git clean -fdq
fi

step "apply fork patch"
cd "$SRC"
if git apply --check "$PATCH" 2>/dev/null; then
  git apply "$PATCH"
  echo "patch applied"
elif git apply --reverse --check "$PATCH" 2>/dev/null; then
  echo "patch already applied"
else
  fail "patch does not apply; the mirror moved. Regenerate 0000-fork-all.patch on Linux"
fi

step "mozconfig"
export MOZCONFIG="${MOZCONFIG:-/c/build/mozconfig.windows}"
[ -f "$MOZCONFIG" ] || fail "mozconfig not found at $MOZCONFIG"

step "bootstrap (interactive; answer yes)"
start=$(date +%s)
./mach bootstrap --application-choice="Firefox for Desktop Artifact Mode" || fail "bootstrap"
echo "bootstrap_seconds=$(( $(date +%s) - start ))"

step "build"
start=$(date +%s)
./mach build || fail "build"
echo "build_seconds=$(( $(date +%s) - start ))"
du -sh "$OBJ" 2>/dev/null || true

step "run"
echo "launching. Verify: window opens, vertical tabs are on by default,"
echo "Ctrl+K opens the command palette, Ctrl+Shift+K toggles it shut."
./mach run
