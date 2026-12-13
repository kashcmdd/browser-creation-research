# E2 — rebase spikes

Two chrome changes applied to a one-month-old Firefox revision, then rebased
onto today's `main`. The point was to measure what a monthly batched rebase
costs us, not to ship a feature.

## Result

| | |
|---|---|
| Base | `7970cb8523` — 2026-11-13 |
| Target | `a032356c11` — 2026-12-12 |
| Upstream commits | 10,545 |
| Spike A conflicts | **0** |
| Spike B conflicts | **0** |

## Spike A — defaults + command palette

`0001-chrome-spike.patch` (6 files, +313 lines):

- `browser/app/profile/firefox.js` — vertical tabs on, telemetry and
  data-reporting off, blank new tab.
- `browser/base/content/browser-main.js` — one import line.
- `browser/base/content/commandPalette.mjs` — new; Accel+K palette, filtered
  actions, arrow/enter/escape handling, defensive around `gBrowser`.
- `browser/base/content/commandPalette.css` — new; canon palette, light + dark.
- `browser/base/content/browser.xhtml` — one stylesheet link.
- `browser/base/jar.mn` — two packaging rows.

## Spike B — restyle existing markup

`0002-tabstrip-spike.patch` (2 files):

- `browser/base/content/navigator-toolbox.inc.xhtml` — a class on
  `<tabs id="tabbrowser-tabs">`.
- `browser/themes/shared/tabbrowser/tabs.css` — `--tab-min-height` 32 → 34 and
  two rules scoped to `.canon-tabs`.

Both files had 26 upstream commits in the window and still applied cleanly,
because the edits sit in regions upstream did not touch.

## Spike C — privacy baseline

`0003-privacy-baseline.patch` (1 file, +55 prefs): RFP + letterboxing, ETP
strict, Total Cookie Protection, referrer trimming, WebRTC address limit,
GPC/DNT, telemetry and studies off, sponsored content off, DoH in TRR-only
mode pinned to Mullvad.

Verified before/after with a local harness: screen spoofed to the window, DPR
forced, `hardwareConcurrency` 12 → 4, canvas hash changed, DNT/GPC on, and an
HTTPS page loads with no plaintext DNS fallback.

Then driven with Marionette: N=1 origin-attribute test shows Total Cookie
Protection working (cookie visible at `cookieBehavior = 0`, absent at `5`), the
content-blocking log shows a real tracker block, and an idle capture shows the
baseline **still phones home** — so P1 fails and filter-list delivery needs a
decision. Details in `docs/05-decision.md`.

## Spike D — cut the phone-home surface

`0004-no-remote-fetch.patch` (1 file): disables the captive-portal and
connectivity probes, Safe Browsing, OCSP, CRLite and region lookup, and pins
`services.settings.server` to a disabled value.

After it, an idle profile reaches three hosts: DoH (ours), `aus5.mozilla.org`
(the update check P1 allows), and `content-signature-2.cdn.mozilla.net`
(settings signatures, which P1 does not). Attribution is SNI-based on a
host-wide capture; see the method note in `docs/05-decision.md`.

## Spike E — silence the default channels

`0005-silence-channels.patch`: telemetry server and Glean endpoints cleared,
Merino/QuickSuggest off, new-tab top sites and feeds off, Push off, OpenH264
off, discovery and speculative connections off.

Re-measured with `MOZ_LOG=nsHostResolver:5` (per-process, not host-wide):
telemetry, Merino, `update.googleapis.com` and `content-signature-2` still
resolve; `aus5` is the allowed update check and `dns.mullvad.net` is our DoH.
Resolution is not upload — see the method note in `docs/05-decision.md`.

## Reproduce

```bash
cd /srv/build/firefox
git switch -c spike/chrome 7970cb8523
git am /path/to/0001-chrome-spike.patch
export MOZCONFIG=~/opencode-work/browser-creation-research/build/mozconfig
touch /srv/build/obj/CLOBBER   # revision changed; artifact obj dir must reset
./mach build && ./mach run
git rebase main                # conflict count
```

## What it means

Additive chrome work rebases clean. A wholesale rewrite of existing chrome
markup would not — and that cost would be ours forever. So: prefs, CSS,
extension APIs and new modules; never replace `tabbrowser-tabs`.
