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
BASE=240969af5975604545e2a230c17bcb3868808f45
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
  mkdir -p "$(dirname "$SRC")"
  git init "$SRC"
  git -C "$SRC" config core.autocrlf false
  git -C "$SRC" remote add origin https://github.com/mozilla-firefox/firefox
  git -C "$SRC" fetch --depth 1 origin "$BASE"
  git -C "$SRC" checkout -f FETCH_HEAD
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
# Normalize CRLF from Windows editors/checkouts; applies cleanly only as LF.
LF_PATCH="$(mktemp)"
tr -d '\r' < "$PATCH" > "$LF_PATCH"
if git apply --check "$LF_PATCH" 2>/dev/null; then
  git apply "$LF_PATCH"
  echo "patch applied"
elif git apply --reverse --check "$LF_PATCH" 2>/dev/null; then
  echo "patch already applied"
else
  fail "patch does not apply at BASE=$BASE. Regenerate 0000-fork-all.patch on Linux"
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

step "verify fork is in the output"
BUILT_PREFS="$OBJ/dist/bin/browser/defaults/preferences/firefox.js"
BUILT_BRANDING="$OBJ/dist/bin/browser/defaults/preferences/firefox-branding.js"
[ -f "$BUILT_BRANDING" ] || fail "built branding prefs missing (patch not in)"
grep -q 'dns\.mullvad\.net' "$BUILT_PREFS" "$BUILT_BRANDING" || fail "privacy baseline missing from built prefs (patch not in)"
grep -q 'sidebar\.verticalTabs", true' "$BUILT_PREFS" "$BUILT_BRANDING" || fail "fork defaults missing from built prefs (patch not in)"
[ -f "$OBJ/dist/bin/browser/chrome/browser/content/browser/commandPalette.mjs" ] || fail "command palette missing from build (patch not in)"
echo "fork markers present in dist/bin"

HERE="$(cd "$(dirname "$0")" && pwd)"
python3 "$HERE/pref_lint.py" "$OBJ/dist/bin" "$SRC/browser/branding/unofficial/pref/firefox-branding.js" || fail "pref-name linter (dead pref in fork prefs)"
python3 "$HERE/url_pref_lint.py" "$OBJ/dist/bin" "$SRC/modules/libpref/init/all.js" || fail "URL-pref linter (unapproved shipped URL default)"

if [ -d "$HERE/../extension" ]; then
  python3 "$HERE/install_builtin_addon.py" "$OBJ/dist/bin" "$HERE/../extension" || fail "builtin addon install"
fi

if [ -f "$(dirname "$0")/policies.json" ]; then
  mkdir -p "$OBJ/dist/bin/distribution"
  cp "$(dirname "$0")/policies.json" "$OBJ/dist/bin/distribution/policies.json"
  echo "installed distribution/policies.json"
fi
python3 "$HERE/fetch_tracking_lists.py" "$OBJ/dist/bin" || fail "tracking-protection list dump"
python3 "$HERE/build_manifest.py" "$OBJ/dist/bin" --base "$BASE" --repo-commit local || fail "build manifest"

step "run"
echo "launching. Verify: window opens, vertical tabs are on by default,"
echo "Ctrl+K opens the command palette."
./mach run
