# E6 — Windows build

The last unmitigated gate: does the fork build, run and behave on the owner's
main machine? Linux is proven (E1); Windows is not, and no VM shortcut exists
(`nitro` has no virtualisation).

This kit is everything needed to run E6 there. It takes roughly 1–2 hours of
wall clock, mostly downloads.

## Prerequisites

| Need | Detail |
|---|---|
| Visual Studio Build Tools 2022 | "Desktop development with C++" workload. ~15 GB. |
| MozillaBuild | <https://ftp.mozilla.org/pub/mozilla.org/mozilla/libraries/win32/MozillaBuildSetup-Latest.exe>. Gives `bash`, `python`, `git`. |
| Disk | ~60 GB free on `C:` (source 6 GB + obj ~1 GB + toolchains + VS). |
| Network | First build downloads the engine artifacts (~1 GB). |

## Steps

1. Copy the patch and mozconfig somewhere Windows can see:
   ```powershell
   mkdir C:\build\patches
   copy \\path\to\browser-creation-research\spike\0000-fork-all.patch C:\build\patches\
   copy \\path\to\browser-creation-research\e6\mozconfig.windows C:\build\mozconfig.windows
   ```
2. Start **MozillaBuild** (`C:\mozilla-build\start-shell.bat`).
3. Run:
   ```bash
   cd /c/build
   bash /c/path/to/e6/setup.sh
   ```
4. Fill in [report.md](report.md) and send it back.

## What "pass" looks like

- `./mach run` opens a window, not just a process.
- **Vertical tabs are on by default** (our `sidebar.verticalTabs` pref).
- **Ctrl+K opens the command palette**; Escape closes it; typing filters;
  Enter runs the first item.
- `e6/fingerprint.html` opens and shows RFP values: `screen` spoofed,
  `devicePixelRatio` forced, DPR/hardware-concurrency reduced, canvas hash
  different from a stock profile.
- The Assistant loads automatically as a built-in add-on (`install_builtin_addon.py`
  copies it into `dist/bin`'s `builtin-addons/assistant/` and lists it in
  `built_in_addons.json`; no AMO signature needed). It appears enabled in
  `about:addons`, the blocker A/B behaves as on Linux (listed host errors,
  control loads), and Ctrl+K is unaffected by it.

## Automated checks in CI

The Windows workflow also runs the pref-name linter, the URL-default linter
(state + fork prefs; only help links, Mullvad DoH, and the offline Remote
Settings dump URL may remain), the built-in Assistant installer, the
distribution policy copy, the build-time tracking-protection list dump
(`fetch_tracking_lists.py`, hashed attachments from Remote Settings), the
Marionette runtime audit (classifier lookup, synthetic Ctrl+K + page
preventDefault, policy active/no unknown, blank prefs, built-in add-on and
private-window permission), a 5-minute idle-egress proxy capture
(`idle_egress.py`, DoH-only allowlist) and writes `BUILD-INFO.json` (provenance
+ per-file sha256 SBOM) into `dist/bin`. See `docs/07-build-runbook.md` §7.1 for the exact commands to
run locally.

## Known differences from Linux

- `MOZ_OBJDIR` uses Windows paths (`C:/build/obj`), not MSYS paths.
- `--disable-updater` must stay out of the mozconfig for artifact builds.
- The first build may need a clobber after any revision change:
  `touch /c/build/obj/CLOBBER`.
- Windows will emit SmartScreen/Defender prompts for unsigned builds. Expected.

## If it fails

Record the exact step and the last 40 lines of output in
[report.md](report.md) under "Failures". The most likely blockers, in order:

1. VS Build Tools missing the C++ workload → `cl.exe` not found.
2. Artifact fetch fails (no prebuilt for this revision) → switch to a full
   build (drop `--enable-artifact-builds`, expect hours).
3. Disk exhaustion during link/download.
4. SmartScreen blocking `firefox.exe` from `C:\build\obj\dist\bin`.
