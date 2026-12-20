# 05 — Decision

The recommendation, the evidence behind it, the strongest case against it, and
the experiments that would overturn it.

## 1. Weighted matrix

Scores 1–5 against the criteria in [01-charter.md §5](01-charter.md). Weights
sum to 100; weighted score normalised to 100.

| Option | Compat (20) | Privacy (20) | UX (15) | L+W (15) | Maint (15) | TTFB (10) | Longev (5) | **Score** |
|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|--:|
| **A. Gecko / Firefox fork (rapid, batched)** | 5 | 5 | 5 | 5 | 3 | 3 | 4 | **89.0** |
| C. CEF embed | 5 | 3 | 4 | 5 | 3 | 4 | 4 | 80.0 |
| D. Qt WebEngine | 5 | 3 | 4 | 5 | 3 | 4 | 3 | 79.0 |
| B. Chromium fork | 5 | 4 | 4 | 5 | 2 | 2 | 3 | 76.0 |
| H. From scratch | 1 | 5 | 5 | 3 | 1 | 1 | 5 | 58.0 |
| F. Servo / Verso | 2 | 3 | 3 | 3 | 2 | 3 | 4 | 54.0 |
| G. Ladybird | 2 | 4 | 3 | 2 | 1 | 2 | 3 | 49.0 |
| E. Webview shell | — | — | — | — | — | — | — | **disqualified** (Gate A, Gate C) |

### Why the scores are what they are

- **A gets 5 on UX, not 3.** This is the score most likely to be doubted, and
  it's the one with the best evidence: Zen Browser has vertical tabs, split
  view and workspaces; Floorp has multi-row tabs and multiple sidebars; both
  are small teams working in CSS/JS over Gecko. Custom UX on Gecko is *shipped
  prior art*, not a hypothesis.
- **A gets 3, not 5, on maintenance.** The two-week cadence is real, and
  rapid-batched makes it monthly rather than annual. The 3 is only defensible
  because of the extension/pref-first architecture plus ESR as a fallback.
- **B stays at 76 despite Helium.** Helium proves the *effort* is feasible for
  two people, which is why B isn't lower. It doesn't move B's privacy score,
  because Helium ships Chromium's fingerprinting defaults and no RFP — the
  evidence is that even a team optimising for privacy on Chromium doesn't
  reach our P4.
- **B's 4 on privacy is a ceiling, not a score for effort.** Brave proves an
  in-engine blocker is possible on Chromium, so *blocking* isn't the problem;
  storage partitioning and fingerprint normalisation would be ours to build.
- **C and D cap at 3 on privacy** because four of the seven privacy layers in
  [04 §1.2](04-privacy-ux.md) need engine control.
- **H scores high on privacy/UX and dies on compatibility and time.**
  It's the honest shape of the from-scratch trade.
- **F/G score high on longevity** — MPL/foundation governance and no
  single-vendor treadmill — and lose everything on compatibility.

## 2. Recommendation

> **Build on Gecko, as a fork of Firefox on the rapid line with a batched
> (~monthly) rebase, with our identity expressed primarily as prefs, patch
> set, a bundled extension, and CSS/JS chrome — in that order.**
>
> **The one-line reason:** RFP-grade fingerprint uniformity exists in Gecko
> and has never shipped in Chromium, and it is the differentiator we chose.
> Everything else follows from that.

### The shape of the thing

```
┌─────────────────────────────────────────────┐
│  our chrome: minimal, vertical OR top tabs   │  CSS + JS + custom elements
│  split view, workspaces, palette, theme      │  (rebase-tolerant surface)
├─────────────────────────────────────────────┤
│  bundled extension: assistant sidebar,       │  WebExtensions API
│  Comet-style newtab, blocking, omnibox rules │  (AI removable, A8)
├─────────────────────────────────────────────┤
│  prefs / policy / patch set: RFP, TCP, DoH,  │  LibreWolf-style, rebase-cheap
│  telemetry removed, no sponsored content     │
├─────────────────────────────────────────────┤
│  Gecko (rapid, batched rebase) — Mozilla     │  we do not fork the engine
└─────────────────────────────────────────────┘
```

The AI surface deliberately sits in the **extension** layer, not the chrome
layer. That gives three properties for free: it survives rebases, it can be
disabled without touching core browsing, and it is written against a public
API instead of internals. Requirements: [06-ai-surface.md](06-ai-surface.md).

### Why rapid-batched, not ESR

Mozilla ships a major every two weeks. Two coherent ways to survive that:

| | ESR (Waterfox model) | **Rapid, batched (chosen)** |
|---|---|---|
| Web features | Runs behind | Current within ~a month |
| Rebase work | Once a year | Monthly, small |
| Security fixes | Free, from ESR line | Must cherry-pick between rebases |
| Failure mode | Slowly obsolete | Rebase debt compounds |
| Fits 2–3 days/week? | Comfortably | Yes, if the chrome is rebase-cheap |

We chose rapid-batched because the browser is meant to be dogfooded and web
features lag is the fastest way to make it annoying. The trade is that we own
the cherry-pick duty, and the escape hatch is real: **swap to ESR and take the
lag** if two consecutive rebase cycles blow the budget. That's a base swap,
not a rewrite — which is precisely why the chrome architecture has to be
rebase-cheap (E2).

### What we explicitly give up

- The ability to change engine internals without C++/Rust work of our own.
- Anything Chromium-specific (some enterprise sites, some DRM edge cases).
- Day-one access to new web features — we're current monthly, not hourly.
- The Chromium feel. Our daily drivers are Brave and Helium; the new browser
  will not be Chrome-shaped unless we deliberately make it so.

### Control experiment

Option C (CEF) is not the plan, but it is the **quantified alternative**. E5
exists so that if Gecko's rebase tax turns out worse than expected, we already
know exactly what we'd trade for it.

## 3. The strongest case against, stated honestly

> "A tiny team cannot maintain a Gecko fork. Firefox's chrome is the least
> stable part of the tree — Mozilla has spent years *removing* customisation
> surface. You'll spend your time re-applying a 4,000-line patch set to a
> browser you don't control, and between rebases you're shipping
> known-vulnerable code. Meanwhile Helium is two people and already ships on
> all three platforms. Do the Chromium thing, ship it, and stop pretending
> Gecko is cheaper."

This is a serious objection, not a straw man — Helium makes it stronger, not
weaker, and that's exactly why it belongs here in full.

Three responses, in order of strength:

1. **The objection prices the wrong work.** It assumes our identity lives in
   patches. If it lives in a bundled extension + prefs + CSS, a rebase is
   mostly "does the extension API still exist" — and WebExtensions is the one
   Firefox surface Mozilla has consistently *kept*. E2 tests exactly this by
   forcing a rebase and counting conflicts.
2. **Helium costs exactly what we don't want to pay.** It ships Chromium's
   fingerprinting posture: no RFP, no uniformity. If that were acceptable, the
   right move isn't "fork Chromium" — it's "install Helium". Forking Chromium
   to reimplement a weaker version of a browser that already exists is the
   worst of both worlds.
3. **If the objection still wins, C wins** — and the matrix says that's a
   9-point difference, not a catastrophe. That's why E5 runs in parallel
   rather than after.

**Dissent recorded:** if we conclude after Phase 2 that the rebase tax exceeds
~2 days per month, the recommendation flips to C, and the privacy plan
degrades to app-layer filtering + DNS + cookie policy. That is an acceptable
product, but it is a different one, and we should say so out loud rather than
pretend the ceiling is the same.

## 4. Experiments

Each has a pass/fail so "it felt fine" isn't the result.

| ID | Experiment | Pass criteria |
|---|---|---|
| **E1** | `mach bootstrap --application-choice=browser` + artifact build + `mach run` on `nitro`, object dir on `/srv` | ✅ **Passed 2026-12-13** — 27 s build, 523 MB obj, 4 s incremental, 6.6 GB total, runs headless |
| **E2** | Implement vertical tree tabs + command palette as chrome changes, then perform a **monthly batched rebase** onto a newer rapid release | ✅ **Passed 2026-12-13** — two spikes, 0 conflicts across 10,545 upstream commits; see results below |
| **E3** | Port the LibreWolf-style privacy baseline (prefs/patch), run P1–P10 | ⚠️ **Partial 2026-12-13** — baseline landed and is active; P4/P5/P6/P8/P9 evidenced, P1/P2/P3/P10 need a GUI session |
| **E4** | Bundle a blocking extension; verify it works with no network and makes no remote calls | Works offline; P1 still passes |
| **E5** | Minimal tabbed CEF shell, run P1–P10 and U1–U5 as a control; also record Brave/Helium results on the same harness | Deliverable is the *numbers*, not a pass |
| **E6** | Windows build + install path on the **physical Windows machine** | Reproducible Windows artifact we can install and drive for a day |
| **E7** | Memo: what it would take to reach P4 (RFP) on a Chromium fork — enumerate the surfaces (canvas, WebGL, fonts, audio, timers, media, CSS) and the work | Honest estimate with a source for each surface; no implementation |
| **E8** | AI surface spike: `sidebar_action` panel + `newtab` override, key from OS keyring, OpenAI-compatible adapter with one hosted preset and one local preset, streaming, page-context consent | A1–A3, A8, A9 pass; A4–A7 specified but not yet built |

E1, E2, E4 are the ones that can kill the recommendation. E3 is expected to
succeed (LibreWolf exists). E5 is insurance and now doubles as our baseline
measurement against Brave and Helium. E6 is the gate nobody should skip. E7
exists so that "Chromium could do it too" is an argument settled by evidence
rather than vibes. E8 is a feasibility check on the part most likely to be
deferred and then become urgent — it only needs to prove the plumbing, not
ship an assistant.

### E6 pass (2026-12-19) — first fully verified Windows fork build

Run `50553590973`, 27m59s, release base `240969af59`. All steps green:
apply (LF), build, static sentinel (prefs + palette file + `application.ini`
Canon), policies installed, **runtime audit** (Marionette headless against the
built `firefox.exe`), smoke test, upload.

Live state observed by the audit: `verticalTabs: true`, `rfp: true`,
`letterboxing: true`, `trrMode: 2` (Mullvad DoH), `mlChat: false`,
`smartwindow: false`, `updateAuto: false`, `cookieBehavior: 5`,
`paletteObject/paletteOverlay: true`, `tabCount: 1`, page loaded
(`contentTitle: audit-ok`). `application.ini`: Vendor=Canon, Name=Canon,
RemotingName=canon, ID `{7c9c2f6e-…}`.

Known artifact-build limits: `Services.appinfo.{ID,vendor,name}` come from
Mozilla's prebuilt `firefox-bin` (runtime shows Mozilla/Firefox; full build
needed to rebrand the shell); binaries unsigned; prebuilt crashreporter/
updater/pingsender still present.

### E6 correction (2026-12-19) — the 2026-12-18 release-base artifact was **stock Firefox**

Claude's static audit of the zip found no fork markers: zero hits for
`dns.mullvad.net`, `sidebar.verticalTabs", true`, `commandPalette.mjs`. The run
was green but the output was upstream Firefox.

Cause chain, from the run log:

1. Windows `git clone` checked out files with **CRLF** (`core.autocrlf`) and
   `actions/checkout` gave the runner a **CRLF patch file**.
2. `git apply` failed on every file (`patch does not apply`).
3. The step still passed because its last command was `git status --short`
   (exit 0) — cmd steps do not fail on intermediate errors.
4. The build compiled stock source; `firefox.exe --version` passes on any
   Firefox.

Fixed in both Windows workflows and `e6/setup.sh`:

- clone with `-c core.autocrlf=false`, patch normalised to LF before apply;
- fail-fast (`|| exit /b 1`) on every command;
- post-apply assertion that the status lists `commandPalette.mjs` and
  `firefox.js`;
- **post-build sentinel** asserting built prefs contain the privacy baseline
  and fork defaults and `commandPalette.mjs` exists in `dist/bin`.

The 2026-12-13 trunk-base artifact had the same question around it; treat any
Windows binary not produced by a run with these checks as unverified.

Fixed after that audit (Rev 19–20): placeholder **Canon** identity in
application.ini/branding (vendor/ID/basename/remoting/display name). **Artifact
builds cannot rebrand `Services.appinfo`** — `ID`/`vendor`/`name` come from
Mozilla's prebuilt `firefox-bin`; a full build is needed for that; the audit
checks `application.ini` on disk and prints runtime appinfo as informational.
Mozilla AI + updater prefs off,
prefs moved out of `firefox.js` into `firefox-branding.js`, build sentinels
point at both prefs files.

Still open from the audit: binaries are unsigned
and `maintenanceservice.exe` should not be installed; artifact builds ship
Mozilla's prebuilt crashreporter/updater/pingsender components and onnxruntime
+ mozilla AI defaults (browser.ml.*, smartwindow, mlpa endpoint); bundled
Remote Settings snapshots freeze revocation data at build date.

### E6 results (2026-12-13) — the Windows gate is open

Built on a `windows-latest` runner, not locally:

| | |
|---|---|
| Base | `a032356c11` (pinned) |
| Job time | **17m43s** end to end |
| Artifact | **392 MB** `dist/bin`, 147 MB zipped |
| Smoke test | `firefox.exe --version` ran |
| Rebuilt at release base | **23m52s**, 386 MB, 2026-12-18 (`240969af59`) |
| Release | `win-build-2026-12-13` |

Three CI failures preceded it, all scaffolding rather than fork code:

1. `mach` asserts `C:\mozilla-build` exists on Windows → install MozillaBuild.
2. `/S` appeared to hang for 81 minutes → actually `Invoke-WebRequest`
   crawling a ~500 MB download with no output; `curl` fixed it.
3. A 7-Zip extraction fallback produced the SFX payload, not the installed
   tree → dropped; `/S` was correct once the download was fast.

What is *not* yet proven: that the window opens on the owner's hardware, that
vertical tabs are on by default, that Ctrl+K opens the palette, and the
fingerprint values under RFP. Those need the machine, not a runner.

### E3 results (2026-12-13) — the baseline works, verification is half done

55 prefs appended to `firefox.js` in [spike/0003-privacy-baseline.patch](../spike/0003-privacy-baseline.patch):
RFP + letterboxing, ETP strict, TCP, referrer trimming, WebRTC address limit,
GPC/DNT, telemetry/studies/normandy off, sponsored and suggested content off,
DoH in TRR-only mode.

Measured with a local fingerprint harness, fresh profile, headless, before and
after the patch:

| Signal | Before | After | Reading |
|---|---|---|---|
| `screen` | 1366×768 | 1280×900 | spoofed to the window |
| `devicePixelRatio` | 1 | 2 | forced |
| `hardwareConcurrency` | 12 | 4 | capped |
| Time zone | UTC | `Atlantic/Reykjavik` | offset-preserving spoof, not literal UTC |
| Canvas hash | `131d03b3` | `6adf9e61` | changed |
| `navigator.doNotTrack` | unspecified | `1` | ours |
| `globalPrivacyControl` | false | true | ours |
| HTTPS page load, TRR-only | — | `example.com` loads | DoH resolves without plaintext fallback |

**What passes:** P2 with a controlled A/B — a cookie set in a third-party frame
is visible first-party with `cookieBehavior = 0` (`plain=1`) and **absent** with
`cookieBehavior = 5` (Total Cookie Protection). P4 and P5 partially (RFP is
active and normalising; no CreepJS/Cover Your Tracks run yet). P6 (TRR-only
load succeeds). P7 statically. P8 (UA unchanged). P9 by construction.

**P3 — bundled blocking works; Mozilla's rate still unmeasured.** The
extension's own blocker, installed in a real browser, cancels a request to a
host on the bundled list while a control request on the same page still loads
(`tracker: error`, `control: loaded`), with extension-off as the control. That
is blocking plus bundled delivery, independent of any list service. What is
still unmeasured is Firefox's own ETP *rate*, below.

**P3 (Firefox ETP) — mechanism works, rate not measured.** The browser's own content-blocking
log on a local probe shows `analytics.twitter.com` blocked
(`events = 32768`, `[[32768, true, 1]]`). But the same probe is blocked in a
stock build too, because standard mode already blocks social trackers — so the
test cannot discriminate strict from standard, and a real block *rate* needs a
controlled tracker list, not four hand-picked URLs.

**P1 — still fails, narrowly, and now precisely measured.** Using
`MOZ_LOG=nsHostResolver:5` gives per-process attribution instead of guessing
from a host-wide capture. Before silencing, a fresh idle profile resolved
telemetry, Merino suggestions, Push, OpenH264, addons/support and default top
sites. After `0005-silence-channels.patch`, the resolver list is:

| Host | Reading |
|---|---|
| `dns.mullvad.net` | our DoH — expected |
| `aus5.mozilla.org` | app update check — allowed by P1 |
| `update.googleapis.com` | component update — hmm |
| `incoming.telemetry.mozilla.org` + `telemetry-incoming.r53-2…` | telemetry DNS still occurs |
| `merino.services.mozilla.com` | suggestions, despite `merino.enabled=false` |
| `content-signature-2.cdn.mozilla.net` | settings signatures |

Important method point: **DNS resolution is not proof of upload.** Resolution can
happen at component init; only the TLS connections carry data. The honest
statement is therefore: the surface is down from "many" to six named hosts, two
of which are allowed, and the remaining four need either endpoint overrides or a
compile-time change. That is a Phase 3 engineering item, not a pref.

Closing it means endpoint overrides for Merino and telemetry plus bundled list
delivery to retire the signature fetch — a Phase 3 item, not a pref tweak.

**Still unmeasured:** P10 (Brave and Helium on the same harness), and the exact
hostnames behind the P1 connections (needs SNI capture or `about:networking`).

### E2 results (2026-12-13) — the rebase is cheap *if we stay additive*

Measured on the real tree, one month apart:

| | |
|---|---|
| Base | `7970cb8523`, 2026-11-13 |
| Target | `a032356c11`, 2026-12-12 |
| Upstream commits in the window | **10,545** |
| Spike A: defaults + command palette | 6 files, +313 lines, **0 conflicts** |
| Spike B: tab-strip restyle in existing markup/CSS | 2 files, **0 conflicts** |
| Upstream churn on our files | 82 commits (`firefox.js`), 26 (tab strip), 7 (`jar.mn`), 5 (`browser-main.js`), 2 (`browser.xhtml`) |
| Build on base → after rebase | 42 s → 16 s (post-clobber) |
| Runtime | headless, 20 s, no palette errors; files packaged into `dist/…/chrome/` |

**The honest reading.** Zero conflicts does not mean "rebase is free forever".
It means our edits landed in regions upstream didn't touch — an appended prefs
block, one import line, two `jar.mn` rows, a new module, and two localised CSS
rules. That is precisely the architecture the plan bets on, and it held under
10,545 commits.

**The rule this establishes.** Stay additive: new files, appended prefs,
extension APIs, and scoped CSS. The risk moves entirely to *rewriting* existing
chrome markup — a wholesale tab-strip rebuild would conflict, and the fix would
be ours to maintain. So the vertical-tab work must be prefs + CSS over the
native implementation, never a replacement of `tabbrowser-tabs`.

Evidence: [spike/](../spike/README.md)
holds both patches and the reproduction steps.

### E1 results (2026-12-13) — the important reinterpretation

E1 passed so easily that it changes what we're actually worried about:

| | Chromium fork (estimated) | Gecko fork (measured) |
|---|---|---|
| First build | hours, CI-scale | **27 s** |
| Incremental chrome edit | minutes | **4 s** |
| Disk | ~100 GB | **6.6 GB** |

Compilation is free **for artifact builds** (they compile only chrome and fetch the engine prebuilt). A full build is hours on CI and needs sccache; see R10. Therefore **the rebase tax is merge conflicts and API
drift, not build time** — which means E2 is the only experiment that matters
for R1, and R1 should be re-read as "can we merge monthly", not "can we
build". A 4-second rebuild also means iteration on chrome is effectively
instant, so the UX work is not gated by tooling.

Two environment caveats carried into Phase 2: runtime GTK is required to
launch (`libgtk-3-0t64` and the X11/DBus/Pulse set), and the content sandbox
cannot start under Ubuntu 24.04's default
`kernel.apparmor_restrict_unprivileged_userns=1` — so sandbox-on privacy
testing needs an AppArmor profile or a sysctl change.

### Review pass (2026-12-18) — fixes and accepted risks

An external review (Claude) read the extension, patches, scripts, workflows
and docs. The actionable extension findings are fixed in code: page text is
now a **user-role** message inside delimiters (never `system`); redaction
covers URLs/query strings, emails, ids, key=value secrets, JWTs, AWS keys,
bearer tokens and private keys, and applies to title/URL/selection too;
the exact payload is shown for confirmation before sending (A4) and every
send is recorded in a local egress log (A7); private windows refuse page
context; SSE handles CRLF and a final event without a trailing blank line;
the blocker registers synchronously, walks labels instead of scanning the
list, skips first-party requests, debounces writes and sets a badge; keys no
longer rewrite the whole session store; the chat keeps conversation history
and has a timeout; the new tab has an in-flight guard; `data_collection_
permissions` is declared.

#### Accepted risks (explicit, not oversights)

| Risk | Why accepted / what to revisit |
|---|---|
| CRLite off, Safe Browsing off | No phishing/malware warnings and no CRLite revocation. **OCSP re-enabled (soft-fail)** after the audit so basic revocation is back. Revisit Safe Browsing before others use it. |
| `security.remote_settings.intermediates.enabled=false` | Sites with incomplete chains can show "unknown issuer". Re-enable if seen. |
| TRR mode 2, captive-portal detection off | **Changed to mode 2 (TRR first, system fallback)**: captive portals and a Mullvad outage no longer brick browsing; DNS falls back to system only while DoH fails. P6 wording relaxed accordingly. |
| RFP forces a light content scheme | Clashes with the dark-first design. **Kept RFP as default** (the chosen wedge); `privacy.fingerprintingProtection` remains the documented opt-in alternative. |
| Base `a032356c11` is trunk (Nightly) | Not a release tag. Move to release tags; R3's "one month behind a critical fix" is not achievable from monthly trunk snapshots. |
| Pref cleanups queued (DNT header entropy, `XOriginPolicy=2`, duplicate region pref) | Not yet in 0000; see `spike/README.md` known drift. |

## 5. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Rebase debt grows past sustainable | **Low** | High | E2: 0 conflicts across 10,545 commits for additive work. Rule: new files, prefs, CSS, extension APIs — never rewrite `tabbrowser-tabs`. ESR stays the base-swap fallback |
| R2 | Windows machine unavailable or too small when E6 lands | Low | High | Confirm RAM/free disk up front; CI runner as backup; E6 is a gate, not a task |
| R3 | We lag a rebase and ship known-vulnerable code | Medium | **Critical** | Monthly rebase; cherry-pick critical fixes between; hard rule: never more than one month behind a known critical fix |
| R4 | Mozilla removes more chrome customisation surface | Medium | Medium | Prefer WebExtensions over internal APIs; keep CEF contingency (E5) warm |
| R5 | RFP breakage makes daily use painful | Medium | Medium | Per-site exception; documented setting; farbling as fallback |
| R6 | Scope creep into engine building | Medium | Medium | Charter non-goal; engine work lives in a separate research track (Q6) |
| R10 | Full-build cost (compile-time phone-home removal, MAR signing for self-hosted updates) | High | Medium | Artifact builds stay the dev loop; budget ccache/sccache + a warm self-hosted runner before the first full build |
| R11 | Privacy prefs weaken security surface (revocation, safe browsing, captive portals, issuer chains) | Medium | High | Accepted explicitly above; revisit each before shipping beyond the owner |
| R7 | Fingerprint "uniqueness" from being a fork | Medium | Medium | Report as Firefox in UA (as LibreWolf/Zen do); test with P8 |
| R8 | Prompt injection turns the assistant into an exfiltration tool | **High** | **Critical** | Read-only first; page content is data not instructions; confirm every action; no cookie/storage access; kill switch |
| R9 | AI quietly becomes load-bearing and breaks core browsing | Medium | High | A8 test; AI in the extension layer only; ship the browser with it disabled |

## 6. Not decided here

- **Language/stack for the chrome code.** Follows from A: JS/TS + CSS, with
  Rust/C++ only if we touch engine-adjacent code. Confirm in E2.
- **Filter-list delivery is an open decision.** P1 shows the browser still
  contacts `content-signature-2.cdn.mozilla.net` for settings signatures.
  Either bundle the lists and stop those fetches (LibreWolf's approach) or
  serve them from the homelab; decide before Phase 3, because it changes both
  the update channel and the "zero unsolicited calls" claim. Bundling fits the
  monthly build cadence; the homelab option breaks when off-tailnet.
- **Update channel: self-hosted on the homelab.** Decided 2026-12-13. Signed
  artifacts served over Tailscale HTTPS, no hardcoded vendor URLs, previous
  version kept for rollback. Linux tarball + Windows installer first; Flatpak
  later if it earns its keep. Details belong in a Phase 3 doc.
- **DoH provider: Mullvad (`https://dns.mullvad.net/dns-query`).** Decided
  2026-12-13 as the E3 default: no logs, no filtering, and portable off the
  tailnet. A self-hosted AdGuard endpoint is the alternative but only works on
  the tailnet, which breaks the browser's DNS when away. Revisit if we ship
  with a resolver picker.
- **Name and branding.** Deferred until there's a build worth naming.
- **Whether we ever move to Servo.** Tracked as Q6; revisit when Servo's
  multiprocess/sandbox story lands on Windows and compatibility closes the gap.

## 7. Next actions

1. Run **E1** on `nitro` (object dir on `/srv`) and append results as a dated
   entry below.
2. Run **E2** as a spike branch, not in `main` — twice, to test repeatability.
3. Run **E5** against Brave and Helium so P10 has a real baseline.
4. Run **E6** on the main Windows machine — MSVC + mozillabuild, ~50 GB free.
5. Run **E8** once the extension skeleton exists: hosted preset + local preset.
6. Only then start the chrome implementation for real.

## Change log

Append-only. Decisions change by adding an entry, not by rewriting history.

| Date | Change | Why |
|---|---|---|
| 2026-12-13 | Rev 1: Gecko/ESR fork recommended; CEF as quantified fallback | Phase 1 research complete; see docs 02–04 |
| 2026-12-13 | Rev 2: base moves ESR → **rapid, batched (monthly)**; ESR becomes fallback | Owner answers: "latest, batched", 2–3 days/week. Features lag would hurt dogfooding |
| 2026-12-13 | Rev 2: Windows risk R2 downgraded High → Low | A physical Windows machine exists; local VM ruled out (no KVM on `nitro`) |
| 2026-12-13 | Rev 2: baseline redefined as Brave + Helium, not stock Firefox; P9/P10 and E7 added | Owner's daily drivers are Chromium forks with privacy features; RFP is the real wedge |
| 2026-12-13 | Rev 3: UX = minimal + vertical **and** top tabs; AI surface specified as extension layer; E8 added; R8/R9 added; update channel = self-hosted homelab | Owner brief: Helium minimalism with both tab modes, BYO-key AI with a Comet-style home |
| 2026-12-13 | Rev 4: Windows = owner's main machine (no spec hunt); AI providers = one OpenAI-compatible adapter + presets (OpenAI, DeepSeek, OpenCode Go, gateways, Ollama/LM Studio/llama.cpp) + custom URL + Anthropic adapter; A9 added | Owner: Windows runs on main; the AI layer must reach local, OpenAI, OpenCode Go and DeepSeek |
| 2026-12-13 | Rev 5: **E1 passed** — 27 s build, 523 MB obj, 4 s incremental, 6.6 GB total, headless launch OK. R1 reinterpreted as a merge-conflict risk, not a build-cost risk | Measured on `nitro`; see [07-build-runbook.md](07-build-runbook.md) |
| 2026-12-13 | Rev 6: E8 skeleton written as a standalone WebExtension (`extension/`) so AI work doesn't block on the fork; keys are session-only pending the keyring host | Owner asked for local/OpenAI/DeepSeek/OpenCode Go support; the extension loads in stock Firefox today |
| 2026-12-13 | Rev 7: **E2 passed** — two chrome spikes rebased across 10,545 upstream commits with 0 conflicts. Rule recorded: stay additive, never rewrite existing chrome markup | Measured on the real tree, one month apart; see `spike/` |
| 2026-12-13 | Rev 8: **E3 partial** — 55-pref privacy baseline landed; RFP/DoH/spoofing evidenced, P1–P3/P10 still need a GUI session. DoH provider set to Mullvad; RFP timezone behaviour corrected to offset-preserving spoof | Measured before/after with a local harness |
| 2026-12-13 | Rev 9: E3 measured further — P2 passes with a controlled A/B; P3 blocking is real but not strict-vs-standard; **P1 fails** (fresh profile still reaches Mozilla/Google/Fastly + DoH). Filter-list delivery added as an open decision | Marionette-driven tests; see E3 results |
| 2026-12-13 | Rev 10: de-Mozilla pass landed (`0005`) and re-measured with `nsHostResolver` logging — surface cut to six named hosts; DNS-vs-upload distinction recorded | Per-process attribution replaced host-wide SNI guessing |
| 2026-12-13 | Rev 11: **bundled blocker** shipped in the extension (`webRequest` + `src/blocklist.json`); A/B shows block + control. Filter-list delivery for *our* blocking is decided: bundled. Mozilla's own lists remain the open item | Installed and tested in a real browser |
| 2026-12-13 | Rev 12: E6 kit written (`e6/`): consolidated single patch, Windows mozconfig, setup script, report template, fingerprint harness. Patch verified to apply cleanly to `main`; the five-in-sequence form did **not** apply and is retired | Windows build needs the owner's machine, so deliver a runnable kit rather than a claim |
| 2026-12-13 | Rev 13: **E6 partial** — Windows CI build green (17m43s, 392 MB artifact, smoke test ran). Runtime checks pending on hardware | GitHub Actions replaces the local toolchain kit |
| 2026-12-18 | Rev 14: review pass — extension fixes (untrusted content as user message, redaction overhaul, payload confirmation + egress log, CRLF SSE, blocker perf/first-party/debounce/badge), accepted risks recorded, historical patches moved, e6 pinned to BASE, "compilation is free" corrected to artifact builds | External review of code, patches and docs |
| 2026-12-18 | Rev 15: pref cleanup in 0000 (DNT, XOriginPolicy, dup region), palette `event.code` + focus restore, markdown rendering, model-list timeout, dead CI step removed | Review follow-up |
| 2026-12-18 | Rev 16: base moved from trunk `a032356c11` to **`release` branch `240969af59`**; 0000 applies cleanly to it (verified on the six touched files from raw.githubusercontent). CI + e6 pinned to it | Review finding #5 |
| 2026-12-18 | Rev 17: Windows build at **release base `240969af59`** green (23m52s, 386 MB, smoke test ran); Taildropped to owner's PC + release `win-build-2026-12-18` | Release-base verification |
| 2026-12-19 | Rev 18: **false green exposed** — 2026-12-18 release-base artifact was stock Firefox (CRLF made `git apply` fail; cmd step passed on last command). Fixed: LF clone/patch, fail-fast, post-apply and post-build sentinels in both Windows workflows + setup.sh. Branding/unsigned/AI-defaults noted open | Claude static audit of zip + CI log |
| 2026-12-19 | Rev 19: 0000 adds placeholder **Canon identity**, Mozilla AI defaults off, updater off; verified applying cleanly to release base files. New Windows run dispatched | Claude audit items #3/#4 and ML default |
| 2026-12-19 | Rev 20: prefs moved to `firefox-branding.js`; palette scope (tabs/bookmarks/history, RFP confirm, light-dark+forced-colors, focus containment); blocker popup with toggle + per-site allowlist; sentinels check both prefs files | Review follow-up |
| 2026-12-19 | Rev 21: **runtime audit** added — CI launches built firefox.exe headless with Marionette and asserts live appID/vendor, vertical tabs, RFP, DoH, ML off, updater off, cookieBehavior, palette object + overlay, and a page load. Closes the static-only verification gap | Review problem #1 |
| 2026-12-19 | Rev 22: P1 endpoint overrides (merino/newtab merino/smartwindow), telemetry pings off, HTTPS-only on, IP Protection off, **OCSP re-enabled**; `e6/policies.json` distribution lockdown; `spike/regen.sh`; download checksum unavailable (404) | Audit leftovers |
| 2026-12-19 | Rev 23: decisions — TRR **mode 2** fallback (captive portals usable), RFP kept default; runtime audit expects mode 2 | Owner delegated the two risk calls |
| 2026-12-19 | Rev 24: runtime audit passes locally on the fork build. Learned artifact builds keep prebuilt app shell → `Services.appinfo` ID/vendor/name still Mozilla; identity check moved to `application.ini` (Canon), runtime appinfo informational; sentinels check `application.ini` | Audit failure diagnosis |
| 2026-12-19 | Rev 25: **E6 pass** — Windows CI build + runtime audit all green at release base; artifact `win-build-2026-12-19` (sha256 9fd16a01…). Human window check still pending; artifact-build identity limit recorded | Run 50553590973 |
| 2026-12-20 | Rev 26: **canon chrome CSS landed** in 0000 (`canonChrome.css`: neutral frame, white omnibox, styled vertical rail, dark + forced-colors). Note: red diagonal URL-bar stripes in early screenshots were Marionette's `:root[remotecontrol]` automation warning, not RFP. Screenshots refreshed; sentinel checks canonChrome.css | Owner: "looks like default Firefox" — design was never implemented in chrome |
| 2026-12-20 | Rev 27: Windows build green with canon chrome CSS (run 50557998273, 26m17s); release `win-build-2026-12-20`, workspace `browser-windows.zip` refreshed | Taildrop still offline; release used |
| 2026-12-20 | Rev 28: audit round — Canon strings in brand.properties/brand.ftl (exe name still Firefox: full build); dropped 7 dead pref names; blanked 39 shipped Mozilla/Google URL prefs + application.ini [AppUpdate] URL; deduped pref block; palette shortcut now a real XUL `<key>` in mainKeyset registered on DOMContentLoaded (no capture-phase listener), role=option/aria-selected/activedescendant, 80ms debounce. Not fixed: unsigned/full-build naming, captive-portal+HTTPS-only on captive Wi-Fi/tailnet 100.64/10, built-in add-on packaging | Claude build review |
| 2026-12-20 | Rev 29: Windows build green with audit round 3 (run 50564117537, 26m24s); release `win-build-2026-12-20-r2`, workspace zip refreshed. Taildrop still offline | Delivery via workspace + release |
| 2026-12-20 | Rev 30: follow-up audit — **Ctrl+K collision** with key_search fixed (removed at register; XTEST-verified chrome opens palette, page preventDefault blocks it); **strict tracking protection wasn't sticking** (ContentBlockingPrefs reset fresh profile to standard) fixed via `EnableTrackingProtection` strict policy in policies.json (fresh profile now strict/tp=true/policy active); runtime audit now asserts category strict, tp on, policy active, blank URL prefs empty, palette key/cmd placement, logs appinfo/version/profile root; artifact appinfo still Mozilla (profile root .../mozilla/firefox) | Claude follow-up review |
| 2026-12-20 | Rev 31: **Assistant is now a built-in add-on** — `e6/install_builtin_addon.py` stages `extension/` under `browser/chrome/browser/builtin-addons/assistant/` and registers it in `built_in_addons.json`; live audit shows `active:true, builtin:true` on a fresh profile (no AMO signing required; solves permanent-install on release). **Pref-name linter** `e6/pref_lint.py` scans the dist (following symlinks, including archives, excluding our own prefs file) for names consumed elsewhere; it caught 2 dead prefs, dropped `app.normandy.enabled` and `app.update.url` (removed upstream Bug 1568994) → 137 prefs all consumed; wired into both CI workflows and setup.sh; audit asserts assistant add-on active+builtin | Built-in add-on path + Claude pref-lint ask |
| 2026-12-20 | Rev 32: **idle egress hygiene + CI traffic capture** — prefs now stop startup update checks (`app.update.checkInstallTime=false`) and GMP/OpenH264/Widevine CDM checks (`media.gmp-manager.updateEnabled=false`); fresh-profile 25s idle capture went from (DoH, aus5.mozilla.org, update.googleapis.com) to DoH-only, then 0 connections in 35s (`e6/idle_egress.py`, probe verifies proxy capture, fail-closed allowlist `dns.mullvad.net`). Runtime audit now includes tracker beacons and asserts `getContentBlockingEvents()!=0` (32768) proving tracking lists loaded, not just prefs set. Added provenance/SBOM `e6/build_manifest.py` → `BUILD-INFO.json` inside dist (base/repo commit, app.ini identity, builtins, config hashes, per-file sha256 inventory). Added weekly `upstream-watch.yml` issue workflow; upstream repo has **no release tags**, so BASE stays exact release-branch SHA (`240969af…`) with weekly head comparison. 138 fork prefs all consumed by linter | Claude review follow-up |
| 2026-12-20 | Rev 33: **patch split + plans** — `spike/split.sh` emits 12 ordered per-concern patches in `spike/series/` from `fork/all` (verified sequentially applied/reversed on the clean release tree; CI still applies consolidated `0000`). Wrote `docs/08-full-build-signing.md` (full-build identity steps, Authenticode/GPG signing, release provenance, updater deferral) and `docs/09-captive-portal-plan.md` (self-hosted 204 endpoint + tailscale serve path + HTTPS-Only net edge cases; still not deployed). `spike/README.md` refreshed to current base/patch/series state | Claude review follow-up |
| 2026-12-20 | Rev 34: Windows pref linter caught `browser.smartwindow.pageMetadata.enabled` set in fork prefs but unconsumed in the Windows release artifact dist (upstream `firefox.js` strips it; `Chat.sys.mjs` copy lacks reader). Dropped it → 138 fork prefs all consumed. Rerunning Windows artifact CI | Pref linter on Windows CI |
| 2026-12-20 | Rev 35: **ETP lists were empty — fixed with bundled build-time dump.** Root cause: Remote Settings was disabled (`data:` server) and `browser.safebrowsing.provider.mozilla.updateURL` blanked, so collection `tracking-protection-lists` never loaded; earlier `32768` event was `STATE_COOKIES_LOADED`, not a blocked tracker. Fix: `e6/fetch_tracking_lists.py` fetches the 36 version-matching tables (~2.8 MB, hash/size verified) from Mozilla Remote Settings at build time into `browser/defaults/settings/main/tracking-protection-lists*`; policy `DisableRemoteSettingsAndAcceptSecurityConsequences` stops network sync while prod server URL loads local dumps; restored internal `moz-sbrs:://antitracking` (removed blank override); fork patch makes `UrlClassifierRemoteSettingsService` read attachments from dump/cache (`get`) instead of CDN download. Runtime audit now launches `about:blank`, waits for classifier tables, asserts `db.lookup(google-analytics.com)` matches `analytics-track-digest256`, then loads page; idle egress still exits with 0 connections incl. probe capture. 137 fork prefs, 50 blank; series now 15 patches. | Windows runtime audit failure + Claude tracking-list review |
| 2026-12-20 | Rev 36: **Windows build r3 green with all audit fixes** (run 50587925711, commit 6e49450, 26m+): tracking-list bundle verified on Windows via classifier lookup, runtime audit passed, idle egress passed with 0 connections. Release `win-build-2026-12-20-r3`, asset `firefox-windows.zip` sha256 `566da558b1923fa0eebe5546c24d5c349f168c9da5c043f187b7e7c0b28b088a`; workspace `browser-windows.zip` refreshed. Idle-egress probe changed to bounded chrome XHR after Windows navigation probe hung. Still open: unsigned artifact-build identity, captive portal endpoint | Delivery: workspace + GitHub release (Taildrop offline) |
| 2026-12-20 | Rev 37: **Review fixes landed + r4 green on public repo.** Kill switches disabled and remaining URL defaults blanked (216 prefs total, 120 blank; URL linter 0 unapproved); policies: dropped unimplemented DisablePocket/invalid RFP pref override, added ExtensionUpdate=false, HttpsOnlyMode=enabled, HttpAllowlist tailnet origins; runtime audit now synthesizes Ctrl+K (opens palette) and preventDefault page (stays closed), asserts active policies/no unknown-policy log, blank prefs, classifier lookup, built-in add-on + `privateBrowsingAllowed:true`; Assistant manifest drops tabs/activeTab; markdown link shows real host; 300s idle egress = 0 connections. Speed: single shallow fetch clone 790s→423s, loadURI audit 320s→13s, `.mozbuild` cache added. Repo made public after secret scan (no tokens/keys found); run 50665663246 green → release `win-build-2026-12-20-r4`, `firefox-windows.zip` sha256 `1e1ca41fb0905604896260a908b4967cd99f96747f10c2e94101f276dd76471c`. Still open: unsigned artifact-build identity/profile path, captive-portal endpoint, full-build/signing | Claude r3 static review + owner approved public repo |
| 2026-12-20 | Rev 38: **r5 green with machine-neutral policies + self-host setup prep.** Removed tailnet IP/MagicDNS from shipped policies.json; `install_policies.py` merges optional gitignored local overlay; docs note HttpAllowlist entries are exact origins (list non-default ports explicitly). Documented manual extension updates with ExtensionUpdate off, Widevine/DRM off, dictionary and geolocation tradeoffs, RFP now plain default. Audit asserts DisablePocket absent and generic active policies. Public repo run 50672522182 green in ~22m with `.mozbuild` cache hit; release `win-build-2026-12-20-r5`, zip sha256 `019b4cde3c8c6b62df5c3efab78cb640dc5d3af10521ac019650ad5cc2152622`. Windows PC `desktop-cugsh8d` is online for self-hosted runner registration | Claude r4 review + owner PC setup |
