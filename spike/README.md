# Fork patches — current state

**Only `0000-fork-all.patch` is current.** Everything in `historical/` is retained
for the audit trail and **must not be applied**: 0003–0005 each contain the
previous blocks, so applying them in order conflicts (the review caught this;
Rev 12 already said the sequence was retired).

| File | Status |
|---|---|
| `0000-fork-all.patch` | **Current.** Single patch, verified against `main` (`a032356c11`). |
| `historical/0001…0005` | Superseded. Documentation of how each block landed. |

## What 0000 contains

- Chrome defaults: vertical tabs on, blank new tab, telemetry off.
- **Prefs live in `browser/branding/unofficial/pref/firefox-branding.js`**, not
  the tail of `firefox.js` (branding file loads later and churns less).
- Command palette (`Ctrl+K`): static commands, open-tab switch, bookmark and
  history search (Places), two-step confirmation for turning RFP off, focus
  containment/restore, theme-aware `light-dark()` + forced-colors CSS.
- Canon tab-strip CSS + `--tab-min-height` change.
- Privacy baseline (RFP + letterboxing, ETP strict, TCP, DoH as TRR-only) —
  see the accepted risks in `docs/05-decision.md`.
- de-Mozilla prefs (remote settings, Safe Browsing, OCSP, CRLite, region,
  telemetry server, Merino, Push, OpenH264, discovery).
- **Identity (placeholder "Canon"):** vendor, app ID, basename, remoting name
  (moq.configure) and display name (branding/unofficial/configure.sh) — so it
  does not collide with real Firefox profiles/remoting. Icons still Firefox's.
- Mozilla AI off (browser.ml.*, smartwindow endpoint/actions, smart tab
  groups) and updater off (app.update.*) until we run our own channel.

## Reproduce

```bash
cd /srv/build/firefox
git worktree add /srv/build/verify <BASE>
cd /srv/build/verify
git apply --check /path/to/spike/0000-fork-all.patch
git apply /path/to/spike/0000-fork-all.patch
```

## Regenerating 0000 (do this instead of hand-editing patches)

The consolidated patch is generated from a branch, never edited by hand.

```bash
# 1. Work on a branch off the pinned base
cd /srv/build/firefox
git switch -c fork/all <BASE>
git apply /path/to/spike/0000-fork-all.patch
# 2. Edit the fork as needed and commit
git add -A && git commit -m "fork: ..."
# 3. Export the single patch and re-verify
git diff <BASE> > /path/to/spike/0000-fork-all.patch
# 4. Bump BASE in .github/workflows/windows-artifact.yml + windows-local.yml,
#    and in e6/setup.sh, then verify apply --check on a clean tree.
```

## Known drift (open)

- `0000` still appends to the end of `firefox.js` — the same spot many patches
  use, so it is the likeliest future conflict. A dedicated prefs file or a
  distribution `policies.json` is the planned fix.
- Pref cleanups done in 0000 (2026-12-18): dropped
  `privacy.donottrackheader.enabled`, dropped
  `network.http.referer.XOriginPolicy=2`, removed the duplicate
  `browser.region.update.enabled`. Still open: reconsider RFP's forced light
  scheme vs `privacy.fingerprintingProtection`; move prefs off the tail of
  `firefox.js` (dedicated prefs file or policy).
