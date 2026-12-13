# E6 report

Fill this in on the Windows machine and send it back, or commit it.

## Environment

| | |
|---|---|
| Windows version | |
| CPU / RAM | |
| Free disk before | |
| Visual Studio Build Tools version | |
| MozillaBuild version | |

## Numbers

| Step | Wall clock | Notes |
|---|---|---|
| Clone (`--depth 1`) | | source size: |
| Bootstrap | | |
| First `mach build` | | obj size: |
| Incremental after touching `browser.xhtml` | | |
| Incremental after touching `commandPalette.mjs` | | |
| Launch to usable window | | |

## Checks

| Check | Result | Notes |
|---|---|---|
| Window opens | | |
| Vertical tabs on by default | | |
| Ctrl+K opens palette | | |
| Escape closes palette | | |
| Typing filters; Enter runs | | |
| Fingerprint harness matches Linux expectations | | paste key values |
| Extension loads | | |
| Blocker blocks listed host + control loads | | |
| No immediate crash within 10 min of use | | |

## Fingerprint values

| Signal | Value |
|---|---|
| `screen` | |
| `devicePixelRatio` | |
| `hardwareConcurrency` | |
| Time zone | |
| Canvas hash | |
| `doNotTrack` / `globalPrivacyControl` | |

## Failures

Paste the failing step and the last 40 lines of output here.

```
```
