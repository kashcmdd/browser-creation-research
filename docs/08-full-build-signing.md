# 08 — Full build and signing plan

**Status: plan only (not started).** Current Windows artifacts are *artifact
builds*: they compile our fork's chrome/prefs/policies over Mozilla's prebuilt
browser binaries. They are adequate for development and privacy/UX validation,
but they are not distributable, signed identically to a real product build, or
fully de-Mozilla'd. This document lists what remains and how to close it.

## What artifact builds leave behind

| Area | Artifact build today | Full build target |
|---|---|---|
| Binary/app shell | Mozilla's prebuilt `firefox.exe`; `Services.appinfo` still reports name `Firefox`, vendor `Mozilla`, old app ID `{ec8030f7…}`; executable name/icon/version resources are Firefox's | Our `browser/moz.configure` values compiled in: vendor Canon, app ID `{7c9c2f6e…}`, basename `Canon`, remoting name `canon`; executable and icon renamed; `Services.appinfo` matches `application.ini` |
| Default profile directory | `DefProfRt` stays `…/mozilla/firefox` (collides with a real Firefox profile root) | Our vendor/basename path (e.g. `…/canon`), no Firefox collision |
| `application.ini` | Patched to Canon vendor/name/ID/remoting; `[AppUpdate] URL=` blanked | Generated consistently from build config |
| Signing | **Unsigned** PE binaries; Windows SmartScreen/Defender prompts | Authenticode-signed binaries + timestamp; signed release archive |
| Remote data lists | Safe Browsing/CRLite/intermediates disabled; any baked data frozen at artifact fetch date; Remote Settings disabled (`data:` URL) | Documented snapshot policy or self-hosted static lists, still no Mozilla phone-home |
| Updater | Disabled by `policies.json` (`DisableAppUpdate`) and prefs | Manual/homegrown release channel; no Mozilla update server |

The fork already sets what a full build needs on the source side:
`browser/moz.configure` (vendor/app ID/basename/remoting name),
`browser/branding/unofficial/configure.sh` (display name Canon),
`brand.ftl`/`brand.properties` (strings), and `build/application.ini.in`.
The remaining branding work for a full build is:

- Set the executable basename/name (e.g. `MOZ_APP_NAME=canon`/branding
  configure override) and macOS bundle id (`MOZ_MACBUNDLE_ID` is still
  `nightlyunofficial`).
- Replace `browser/branding/unofficial/` icon/bitmap assets (currently
  Nightly/Firefox artwork) and Windows `branding.nsi` installer metadata;
  decide whether the exe is `Canon.exe` or `canon.exe`.
- Pick a real product name before external distribution; "Canon" is a
  placeholder and may collide with existing brands.

## Phase F1 — full builds

### Linux (`nitro`)

1. Copy the existing mozconfig and drop `ac_add_options
   --enable-artifact-builds`; add `ac_add_options --enable-branding=unofficial`
   if not already set (check `build/mozconfig` and `e6/mozconfig.windows`).
2. `cd /srv/build/firefox && ./mach bootstrap --application-choice=browser`
   (non-artifact package set needs clang/rust/GTK headers; nitro already has
   most of it).
3. Full build: `./mach build` (expect 1–3 h on nitro's 12 threads / 23 GiB;
   budget ~40–60 GB disk in `/srv`). Artifact-only `libxul` fetch no longer
   happens; ccache in `/srv/build/ccache` will pay off on rebases.
4. `./mach package` if a distributable tarball is wanted, then run the local
   audit scripts from [07](07-build-runbook.md) §7.1 plus check:
   `Services.appinfo.name == "Canon"`, vendor `Canon`, ID matches
   `{7c9c2f6e-…}`, `DefProfRt` has no `mozilla/firefox` segment, and the
   executable/icon are Canon's.

### Windows

1. Preferred: the owner's Windows desktop once it is back online (same machine
   as E6), or a self-hosted Windows runner with ~60 GB free and 16+ GB RAM.
   A full build on a GitHub-hosted `windows-latest` runner is not practical
   for routine iteration (multi-hour compile, runner timeout/cost).
2. Install VS Build Tools C++ workload + MozillaBuild; run `./mach bootstrap`
   with the **non-artifact** Firefox Desktop choice (the artifact packages are
   a no-op on this tree, see [07](07-build-runbook.md) §6).
3. Build with the non-artifact mozconfig (no `--enable-artifact-builds`), then
   package/zip. Run `e6/pref_lint.py`, `e6/install_builtin_addon.py`,
   `e6/runtime_audit.py`, `e6/idle_egress.py`, and `e6/build_manifest.py` as
   in CI, plus the `Services.appinfo` / exe-name / icon assertions above.

Acceptance for F1: one Linux and one Windows build where `Services.appinfo`
and on-disk identity are Canon, all audit/egress/pref checks pass, and the
only remaining blockers are signing and update distribution.

## Phase F2 — signing and release provenance

### Windows Authenticode

1. Obtain an OV or EV code-signing certificate (hardware token/HSM) or use
   Azure Trusted Signing (cloud signing; cheap for open-source-like projects
   but requires identity validation and a signing account). Keep the private
   key/cert out of the repo; CI gets a short-lived signing identity or signs
   on a release machine.
2. Sign every shipping PE binary after build/package (`firefox.exe`/renamed
   exe, `libxul.dll` and other `.dll`s/`.exe`s under `dist/bin`, the installer
   if we build one) with `signtool sign /fd SHA256 /tr <RFC3161 URL> /td SHA256`.
   Signing order: sign leaves first, then any wrapper/installer.
3. Verify with `signtool verify /pa /v` on a sample set; record signer
   subject/thumbprint and timestamp in `BUILD-INFO.json` (extend
   `e6/build_manifest.py`).
4. SmartScreen reputation accrues from signing + download history; EV helps
   immediately, OV over time. Expect warnings on the first releases.

### Linux

Sign the release tarball/AppImage with a dedicated project GPG key or
`minisign`; publish detached `.asc`/`.sig` next to the artifact and the
sha256. Keep the key offline/encrypted, not in CI secrets where avoidable.

### Release artifact + provenance

- Keep `BUILD-INFO.json` inside the zip (already generated per build) and
  publish the zip's sha256 in the release notes alongside the pinned Firefox
  base SHA and repo commit.
- The consolidated patch `spike/0000-fork-all.patch` is the source of truth;
  the per-concern series in `spike/series/` is for review/bisect/rebase.
- Signing status, certificate subject/expiry, and verification command belong
  in the release notes until there is an automated release workflow.

### Extension updates (manual while ExtensionUpdate is off)

`ExtensionUpdate: false` in `policies.json` plus `extensions.update.enabled=false`
means installed third-party extensions (for example uBlock Origin) do **not**
auto-update. The built-in Assistant is versioned with the browser and refreshed
by a monthly rebuild. For any additional extension, update manually: download
the current signed XPI from AMO (or a self-hosted update manifest later),
verify its add-on id/signature, install it via `about:addons`, then remove the
old version. Revisit a homelab `ExtensionSettings` update URL when self-hosting
extensions.

### DRM, dictionaries, geolocation tradeoffs from the URL blanking

- `media.gmp-widevinecdm.enabled=false` disables Widevine CDM (no Netflix,
  Disney+, Spotify web DRM until explicitly opted in). A future `about:canon`
  switch should enable the pref and restore an explicit visible GMP download
  host. The GMP/CDM manager update URL is blanked/disabled by default.
- `browser.dictionaries.download.url=""` means no online spellcheck dictionary
  downloads; only dictionaries shipped under `dictionaries/` are available.
- `geo.provider.network.url=""` makes geolocation fail rather than prompt;
  this is intentional for privacy. Deny Location by permission policy if a
  cleaner promptless denial is wanted later.
- `privacy.resistFingerprinting` is a plain fork default now that the invalid
  policy-pref entry was removed; it can be changed in `about:config` by the
  user (intended; lock it via a custom policy if that changes later).

### Updates (deferred)

A full build still contains Mozilla's updater. We keep it off via
`policies.json` + `app.update.*` prefs and ship manual releases. Self-hosted
automatic updates need our own MAR signing keys, update server, and enterprise
policy/config override; treat that as a separate project after F1/F2.

## Cost notes

| Item | Rough cost/effort |
|---|---|
| Full Windows build machine / runner | existing desktop or self-hosted runner; 1–3 h per clean build |
| Azure Trusted Signing or OV cert | subscription or ~$200–500/yr depending on option |
| SmartScreen reputation | weeks/months of signed releases for OV; EV immediate |
| Linux GPG/minisign | free; key custody is the cost |
