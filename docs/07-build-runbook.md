# 07 — Build runbook (E1)

How to turn a machine into a machine that builds our browser, and what the
numbers were. Linux first; Windows variant at the end.

This is the procedure behind **E1** in [05-decision.md](05-decision.md). Keep
it executable, not aspirational: if a step doesn't work, fix it here.

## 1. Layout

| Purpose | Path | Notes |
|---|---|---|
| Source checkout | `/srv/build/firefox` | Git mirror of mozilla-central, `--depth 1` |
| Object dir | `/srv/build/obj` | 10–25 GB artifact build |
| ccache | `/srv/build/ccache` | Survives rebases; never in the repo |
| Mozconfig | `build/mozconfig` (this repo) | Copied or `MOZCONFIG=`ed |

`/srv` is a 331 GB LV with ~292 GB free and is `riley`-owned, so no sudo is
needed for any of the above. `$HOME` and `/tmp` are on the 98 GB root LV —
avoid them for build output.

## 2. One-time system setup (sudo)

```bash
# Cache sudo for the bootstrap (credentials last ~15 min).
sudo -S -p '' -v < <(cat "$SUDO_FILE")

./mach bootstrap --application-choice=browser
```

Bootstrap installs the native toolchain (clang, rust, GTK/DBus/X11 dev
headers) and a build dependencies check. Everything it installs is system
level; everything after this is user-level.

## 3. Source

```bash
git clone --depth 1 https://github.com/mozilla-firefox/firefox /srv/build/firefox
```

`--depth 1` is enough for an artifact build. A full-history checkout is only
needed for archaeology (`git log -S` on engine code), which is a different
activity.

## 4. Build and run

```bash
export MOZCONFIG="$HOME/opencode-work/browser-creation-research/build/mozconfig"
cd /srv/build/firefox
./mach build
./mach run
```

`mach build` on a fresh artifact build pulls a prebuilt `libxul` and compiles
the frontend; the object dir stays small. Incremental rebuilds after a chrome
edit are the number that matters, not the first build.

## 5. What E1 records

Fill this in when the run completes. Numbers, not adjectives.

| Metric | Value (`nitro`, 2026-12-13) |
|---|---|
| Bootstrap wall-clock | **20 s** (hollow — installed `watchman` only) |
| Toolchain cache (`~/.mozbuild`) | 771 MB |
| Clone wall-clock | not measured (backgrounded) |
| Clone disk used | **6.1 GB**, 496,174 files |
| First `mach build` wall-clock | **27 s** |
| Object dir after first build | **523 MB** |
| `./mach run` starts | **yes** — headless, survived a 25 s timeout |
| Incremental rebuild, `browser.xhtml` touched | **4 s** |
| Incremental rebuild, `tabbrowser.js` touched | **4 s** |
| Total `/srv` after build | **~6.6 GB** |

Pass criteria: runnable build in one working day ✅ (minutes), under 25 GB ✅
(6.6 GB), incremental rebuild under 10 min ✅ (4 s).

### The finding that matters

Recompilation is not the cost. **4 seconds** to pick up a chrome edit means the
monthly rebase budget is entirely about *merge conflicts and API drift*, not
build time. That reframes E2: it isn't testing whether we can afford to build,
it's testing whether we can afford to merge.

Two environment facts worth carrying forward:

- **Runtime GTK is required even for artifact builds.** Compilation succeeded
  with no GTK at all; launching failed on `libgtk-3.so.0`. Installed
  `libgtk-3-0t64` plus the X11/DBus/Pulse runtime set.
- **The content sandbox can't initialise here.** `unshare(CLONE_NEWPID)`
  returns `EPERM` because `kernel.apparmor_restrict_unprivileged_userns=1`
  (Ubuntu 24.04 default). Launch works with
  `MOZ_DISABLE_CONTENT_SANDBOX=1`, but **sandbox-on privacy testing needs an
  AppArmor profile or a sysctl change** — relevant to P1–P10, not just E1.

## 6. Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `bootstrap` refuses to continue | Missing system deps | Re-run with sudo cached; check the list it prints |
| Linker OOM / killed | `-j12` on 16 GiB available | Drop `MOZ_MAKE_FLAGS` to `-j6` |
| `mach` can't find python | Py env not initialised | `./mach --help` once to let it bootstrap its venv |
| Build writes to `$HOME` | `MOZ_OBJDIR` not picked up | Confirm `MOZCONFIG` points at `build/mozconfig` |
| `mach` rejects `--no-interactive` | It's a *global* flag | `./mach --no-interactive bootstrap ...`, not `bootstrap --no-interactive` |
| Bootstrap "succeeds" in ~20 s but installs no compiler | On this tree `install_browser_artifact_mode_packages()` is a **no-op**; deps come from the build's own toolchain artifacts ("234 bootstrappable toolchains") | Don't trust the timing; verify with `mach configure` |
| `--enable-optimize is not available` | Artifact builds don't accept it | Drop it from the mozconfig |
| `--disable-updater` unsupported with artifact builds | Downloaded binaries were built with the updater | Drop it; the updater stays |
| `sudo: a terminal is required` inside bootstrap | mach's `sudo` subprocess doesn't inherit the `sudo -v` cache | Install/verify deps yourself if bootstrap needs root |
| Artifact build wants a different revision | Prebuilt artifacts are per-revision | Use a release/ESR-ish revision or switch to a full build |

## 7. The Windows variant (main machine)

Same shape, different toolchain. Do this on the Windows box, not in `nitro`
(no virtualisation available, so no VM shortcut).

1. Install **Visual Studio Build Tools** with the Desktop C++ workload.
2. Install **MozillaBuild** (`mozillabuild`), which provides `mach`,
   `bash`, `git`, `python` wrappers.
3. From a MozillaBuild shell:
   ```bash
   git clone --depth 1 https://github.com/mozilla-firefox/firefox C:/build/firefox
   cd C:/build/firefox
   ./mach bootstrap --application-choice=browser
   ./mach build
   ```
4. Budget ~50 GB free and 16 GB RAM. Record the same table as §5.

Cross-compiling Linux → Windows is not supported for either engine; don't try.

## 7.1 Automated checks (Linux local + Windows CI)

Every Windows artifact build (`windows-artifact.yml`) runs these after `mach
build`, in order, and fails on the first problem:

| Step | Script | What it proves |
|---|---|---|
| Pref-name linter | `e6/pref_lint.py` | Every `pref("name")` in the fork's `firefox-branding.js` is consumed elsewhere in the dist; catches dead/no-op pref names |
| URL-default linter | `e6/url_pref_lint.py` | Merges base `all.js` + built `firefox.js` + fork `firefox-branding.js`; fails on any shipped network URL default except 15 static help links, Mullvad DoH, and the offline Remote Settings dump URL |
| Fork markers | inline PowerShell | Branding prefs, palette files, canon CSS, and `application.ini` Canon vendor/ID are in the output |
| Built-in Assistant | `e6/install_builtin_addon.py` | Stages `extension/` under `builtin-addons/assistant/` and lists it in `built_in_addons.json`; no AMO signature required |
| Distribution policies | `e6/install_policies.py` | Writes generic machine-neutral `policies.json` (telemetry/studies/update off, strict ETP locked, configured prefs defaulted); optional gitignored/local `policies.local.json` overlay adds site-specific `HttpAllowlist` |
| Runtime audit | `e6/runtime_audit.py` | Live Marionette assertions: prefs, strict ETP, policy ACTIVE, tracking probe blocked (events 32768), palette key/cmd placement, Assistant built-in active, blanked URLs, appinfo/profile/version logged |
| Tracking-list dump | `e6/fetch_tracking_lists.py` | Fetches the version-matching `tracking-protection-lists` records + 36 attachments (~2.8 MB, hash/size verified) from Mozilla Remote Settings at build time into `browser/defaults/settings/main/`; `DisableRemoteSettingsAndAcceptSecurityConsequences` policy keeps network sync off while prod server URL lets local dumps load |
| Runtime audit (cont.) | `e6/runtime_audit.py` | Waits for classifier tables, asserts `db.lookup(google-analytics.com)` matches `analytics-track-digest256`, then loads page |
| Idle egress audit | `e6/idle_egress.py` | 5-minute (300s) idle fresh profile through a loopback logging proxy: capture probe works, no unsolicited connections except DoH |
| Build manifest | `e6/build_manifest.py` | Writes `BUILD-INFO.json` (base SHA, repo commit, app identity, builtins, config hashes, per-file sha256 inventory) into `dist/bin` |

Local equivalents (run against the Linux artifact build, with
`AUDIT_SANDBOX_OFF=1` on nitro because AppArmor blocks the content sandbox):

```bash
python3 e6/pref_lint.py /srv/build/obj-id/dist/bin /srv/build/idw/browser/branding/unofficial/pref/firefox-branding.js
python3 e6/url_pref_lint.py /srv/build/obj-id/dist/bin /srv/build/idw/modules/libpref/init/all.js
python3 e6/install_builtin_addon.py /srv/build/obj-id/dist/bin extension
python3 e6/install_policies.py /srv/build/obj-id/dist/bin
python3 e6/fetch_tracking_lists.py /srv/build/obj-id/dist/bin
python3 e6/runtime_audit.py /srv/build/obj-id/dist/bin/firefox
python3 e6/idle_egress.py /srv/build/obj-id/dist/bin/firefox
python3 e6/build_manifest.py /srv/build/obj-id/dist/bin --base 240969af5975604545e2a230c17bcb3868808f45 --repo-commit local
```

**Base pinning:** `mozilla-firefox/firefox` has no release tags, only moving
relbranch heads (`release`, ESR branches). BASE is therefore the exact
`refs/heads/release` SHA, and `upstream-watch.yml` runs weekly to open an issue
when the head moves past it.

## 8. Results log

Append one entry per run. Never overwrite a previous entry.

### 2026-12-13 — `nitro`, first attempt

Facts as they land:

- Source: `--depth 1` clone of the git mirror → **6.0 GB**, 496,174 files
- Bootstrap attempt 1: failed in **4 s** — `--no-interactive` is a global
  mach flag, not a `bootstrap` argument
- Bootstrap attempt 2: `./mach --no-interactive bootstrap
  --application-choice="Firefox for Desktop Artifact Mode" --no-agentic-tools`
  → exit 0 in **20 s**, but that's hollow: it installed `watchman` only and
  the tree's Linux browser package list is a no-op
- Root cause of the confusion: artifact mode fetches its own toolchains
  (`checking for bootstrappable toolchains... 234 found`), so no system
  compiler is required
- `mach configure` → three passes to fix the mozconfig: `--enable-optimize`
  not available, then `--disable-updater` conflicts with artifact builds

**Outcome: E1 passes.**

| | |
|---|---|
| First build | 27 s |
| Object dir | 523 MB |
| Incremental (chrome) | 4 s |
| Launch | headless, stable |
| Total disk | 6.6 GB |

Blockers hit and their fixes are in §6. The one that isn't a build blocker but
will bite later: the content sandbox needs unprivileged user namespaces, which
Ubuntu 24.04 restricts by AppArmor policy.
