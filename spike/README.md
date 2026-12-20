# Fork patches — current state

**`0000-fork-all.patch` is the consolidated patch CI applies.** The per-commit
series in `series/` mirrors the same commits for review/bisect/rebase;
`historical/` is retained for the audit trail and **must not be applied** (old
0003–0005 contain duplicate blocks; the sequence was retired in Rev 12).

| Path | Status |
|---|---|
| `0000-fork-all.patch` | **Current.** Consolidated diff, verified with `git apply --check` against the pinned release base `240969af5975604545e2a230c17bcb3868808f45`. |
| `series/NNNN-*.patch` | **Current, review/bisect only.** 13 incremental per-concern patches from `fork/all`; apply oldest→newest. Regenerate with `spike/split.sh`; CI still applies only `0000`. |
| `historical/0001…0005` | Superseded. Documentation of how each block landed. |

## What 0000 contains

- Chrome defaults: vertical tabs on, blank new tab, telemetry off.
- **Prefs live in `browser/branding/unofficial/pref/firefox-branding.js`**, not
  the tail of `firefox.js` (branding file loads later and churns less).
- Command palette (`Ctrl+K`): static commands, open-tab switch, bookmark and
  history search (Places), two-step confirmation for turning RFP off, focus
  containment/restore, theme-aware `light-dark()` + forced-colors CSS. The
  colliding `key_search` (l10n accel+K) key is removed at register time so the
  palette owns Ctrl+K; a page can still `preventDefault()` it.
- Canon tab-strip CSS + `--tab-min-height` change; neutral frame, white
  omnibox, styled vertical rail, dark + forced-colors (`canonChrome.css`).
- Privacy baseline (RFP + letterboxing, ETP strict via policy, TCP, DoH TRR
  mode 2, HTTPS-Only, OCSP re-enabled) — see accepted risks in
  `docs/05-decision.md`.
- de-Mozilla prefs (remote settings, Safe Browsing, OCSP, CRLite, region,
  telemetry server, Merino, Push, OpenH264, discovery), startup update/GMP CDM
  checks off, `[AppUpdate] URL=` blank.
- **Identity (placeholder "Canon"):** vendor, app ID, basename, remoting name
  (`browser/moz.configure`), display name (`branding/unofficial/configure.sh`)
  and brand strings. Artifact builds keep Mozilla's prebuilt binary shell
  (`Services.appinfo`, exe name/icon) until the full build in
  `docs/08-full-build-signing.md`.
- Mozilla AI off (`browser.ml.*`, smartwindow endpoint/actions, smart tab
  groups) and updater off (`app.update.*`) until we run our own channel.
- 138 fork prefs, all consumed somewhere in the dist (checked by
  `e6/pref_lint.py` in CI).

## Reproduce

```bash
cd /srv/build/firefox
git worktree add /srv/build/verify 240969af5975604545e2a230c17bcb3868808f45
cd /srv/build/verify
git apply --check /path/to/spike/0000-fork-all.patch
git apply /path/to/spike/0000-fork-all.patch
```

## Regenerating

The consolidated patch and the series are generated from the `fork/all`
branch, never edited by hand:

```bash
# 1. Work in /srv/build/idw (worktree on fork/all), commit each concern
# 2. Regenerate consolidated patch + series
spike/regen.sh /srv/build/firefox
spike/split.sh /srv/build/firefox
# 3. Verify both against a clean pinned release tree:
#    git apply --check spike/0000-fork-all.patch
#    for p in spike/series/*.patch; do git apply \"$p\"; done
# 4. Bump BASE in .github/workflows/windows-artifact.yml,
#    windows-local.yml, setup.sh and upstream-watch.yml together with the rebase.
```

Note: the local `/srv/build/firefox` `main` branch still points at the retired
trunk commit `a032356c11`; `regen.sh` diffs `main..fork/all`, and the result is
verified against the pinned release base `240969af…` (the CI checkout). Keep an
eye on this when rebasing; the real gate is `git apply --check` on the release
base in CI.
