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

| Metric | Value |
|---|---|
| Bootstrap wall-clock | |
| Bootstrap disk used | |
| Clone wall-clock | |
| Clone disk used | |
| First `mach build` wall-clock | |
| Object dir size after first build | |
| `./mach run` starts a window | yes / no |
| Incremental rebuild after touching `browser.xhtml` | |
| Incremental rebuild after touching a `.js` chrome file | |
| Total disk `/srv` after build | |

Pass criteria (from the decision doc): runnable build in one working day,
under 25 GB on `/srv`, incremental rebuild under 10 minutes.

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
