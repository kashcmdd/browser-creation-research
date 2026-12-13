# 02 — Landscape

Who builds the engines, who builds browsers on them, and what we can steal
from each.

## 1. The engines

There are only three engines with real web reach, plus two credible
independent ones and one legacy option.

| Engine | Written in | Home | Real-world reach | Linux | Windows |
|---|---|---|---|---|---|
| **Blink** (Chromium) | C++ | Google | Chrome, Edge, Brave, Vivaldi, Opera, Electron, CEF, Qt WebEngine | ✅ | ✅ |
| **Gecko** | C++ / Rust | Mozilla | Firefox, Tor Browser, LibreWolf, Zen, Floorp, Waterfox, Mullvad | ✅ | ✅ |
| **WebKit** | C++ | Apple | Safari, all iOS browsers, WebKitGTK/WPE on Linux, WKWebView on macOS | ✅ (WebKitGTK) | ⚠️ no maintained port |
| **Servo** | Rust | Linux Foundation Europe | Verso is the reference embedder; no mass-market browser yet | ✅ | ✅ (but young) |
| **LibWeb** (Ladybird) | C++ | Ladybird Browser Initiative | Ladybird alpha, macOS + Linux only | ✅ | ❌ not yet |
| **Goanna** | C++ | Pale Moon / Moonchild | Pale Moon, Basilisk; Gecko fork of an old ESR | ✅ | ✅ |

Engines that matter for our decision: **Gecko, Blink, and (for research) Servo
and LibWeb.** WebKit is out on Gate B — there is no maintained Windows port
outside of Apple's own WKWebView, which we can't rebuild. Goanna is out on
maintenance: it is a fork of a Gecko that Mozilla stopped supporting, so it
inherits neither new web features nor security fixes at the rate we'd need.

## 2. Engine notes

### Blink / Chromium

- The compatibility baseline. Almost every "it works in my browser" claim on
  the web means "it works in Blink".
- Embedding is well-trodden: **CEF** wraps the content layer with a stable
  C/C++ API, **Qt WebEngine** wraps it for Qt/QML apps, and **Electron** wraps
  it for JS apps.
- Forking it as a *browser* is what Brave, Vivaldi, and Edge do. All three
  carry a large rebase cost and a permanent, uneasy relationship with
  Google's upstream direction.
- De-Googling is a project of its own: ungoogled-chromium exists precisely
  because removing the Google service integrations, default search deals,
  metrics and network calls from a Chromium build is non-trivial.
- Build reality: a full Chromium build wants ~100 GB disk and a lot of RAM.
  `nitro` cannot host one. CEF sidesteps this because binaries are
  prebuilt.

> **Takeaway:** best compatibility, worst ownership economics. Good as an
> *engine we embed*, expensive as an *engine we fork*.

### Gecko / Firefox

- Native on Linux and Windows from one tree, which is exactly our platform
  requirement.
- The browser chrome is **not a native toolkit**. Firefox's own UI is
  `browser.xhtml` styled with CSS and scripted with JS, using custom elements.
  That is why forks like Zen and Floorp can do genuinely radical UI work
  (vertical tabs, split view, workspaces, a minimal sidebar-first layout)
  without rewriting C++.
- The privacy stack is the most mature of any engine and, crucially, is
  *documented precedent we can copy*: Total Cookie Protection, Enhanced
  Tracking Protection, DNS-over-HTTPS, and **Resist Fingerprinting (RFP)**,
  which Tor Browser and Mullvad Browser ship as their anti-fingerprinting
  layer.
- WebExtensions is the extension API, and it's the same one Firefox
  extensions target — so uBlock Origin works unmodified, unlike on
  Manifest V3 Chromium.
- Release cadence is the main hazard: since Firefox 155 (2026-09-01) Mozilla
  ships a new major version **every two weeks**. ESR 153 is the current
  extended-support line and only takes security fixes between majors.
- Build reality: `mach bootstrap` + an **artifact build** is the pragmatic
  local loop; a full LTO build is out of reach on `nitro`.

> **Takeaway:** the only option that scores well on *all* of
> compatibility, privacy depth, UX control and dual-platform support.

### Servo

- Rust engine, explicitly repositioned around **embedding** rather than being
  a standalone browser. Multi-platform by design: Linux, macOS, Windows,
  Android, OpenHarmony.
- **Verso** is the reference browser built on it, and its author's writeups are
  the best available documentation of what embedding Servo actually involves
  (compositor per window, IPC for chrome↔content, packaging pain).
- Known gaps that matter to us: multiprocess/site isolation and sandboxing are
  immature on Windows; overall web compatibility is far behind Gecko/Blink.
- Development is real and funded but small (public reporting puts it at well
  under $10k/month of sponsored work).

> **Takeaway:** excellent research substrate and a genuine path to owning an
> engine in Rust, but not a base for a daily-driver browser in this
> timeframe.

### LibWeb / Ladybird

- A from-scratch engine and browser, non-profit backed, **alpha since
  2026-11-23** on macOS and Linux. The alpha is explicitly described as
  "some websites won't work, and it will crash sometimes", with no security
  promises yet and an active call for people to attack it.
- Ships its own HTML parser, CSS engine, JS engine (LibJS), and now a
  multi-threaded layout and tiled compositor.
- No Windows build at alpha time.

> **Takeaway:** proof that from-scratch is possible, and a good source of
> design ideas and people to learn from. Not a foundation.

## 3. Browser products worth studying

These are the closest prior art to what we want. Each one is a different
answer to "how much do you own?"

| Product | Base | What they own | Privacy angle | UX angle |
|---|---|---|---|---|
| **Brave** | Chromium fork | Patches, Shields, update channel | adblock-rust + filter lists, fingerprint "farbling" (randomised per-session values), telemetry opt-in | Mostly stock Chromium chrome |
| **Helium** | ungoogled-chromium fork | Patch set + minimal UI + update service | Google calls stripped, uBO bundled with community lists, third-party cookies off, **no RFP** | Minimal, distraction-free; GPL-3.0; **two-person team**, Win/mac/Linux, still beta |
| **Vivaldi** | Chromium + own UI layer | The entire UI, built in HTML/CSS/JS above Chromium | No profiling; tracker/ad blocking | Extremely custom: tab stacks, panels, quick commands, mail/calendar |
| **LibreWolf** | Firefox, rapid track | Defaults + patch set | Removes telemetry, bundles uBO, RFP on by default, no sponsored content | Stock Firefox |
| **Tor Browser / Mullvad** | Firefox ESR | Hardening patches + network | RFP + letterboxing (fixed content viewport so window size can't fingerprint), state isolation | Stock-ish |
| **Zen Browser** | Firefox, rapid track | Chrome layout | Standard Firefox privacy posture | Radical: minimal chrome, vertical tabs, split view, workspaces |
| **Floorp** | Firefox, rapid track | Chrome layout + features | Moderately hardened | Multiple sidebars, layout customisation |
| **Waterfox** | Firefox ESR | Defaults + built-ins | Built-in ad blocker, DoH-via-OHTTP | Tree tabs, slower cadence |

### What each one actually teaches us

1. **Brave**: an ad blocker shipped *in the engine* is a real product
   differentiator, and randomised fingerprint values ("farbling") are a
   gentler alternative to RFP's "make everyone identical".
2. **Vivaldi**: you can own a totally custom UI without owning the engine —
   but you inherit Chromium's release treadmill, and your UI layer is glued
   to internal APIs.
3. **LibreWolf**: the privacy delta over stock Firefox is achievable as a
   *patch set plus defaults*, without forking the engine's core. That is the
   cheapest credible version of our G2.
4. **Tor/Mullvad**: RFP + letterboxing is the strongest fingerprinting
   defence that ships in a real browser, and it is implemented in Gecko
   already — we would be reusing, not inventing.
5. **Zen/Floorp**: a small team *can* restructure Firefox's chrome
   substantially. This is the single most important existence proof for our
   G3, and it directly rebuts "custom UX requires forking Chromium".
6. **Waterfox**: ESR-based forks trade feature freshness for a maintainable
   cadence — a useful dial for Q1.
7. **Helium**: a *two-person* team ships a three-platform privacy Chromium
   fork with a genuinely different UI, GPL-3.0, in beta. This is the strongest
   single piece of evidence for the Chromium path — the barrier is lower than
   "Brave has 100 engineers" suggests. Which means: if we fork Chromium, our
   differentiator cannot be "privacy + minimal UI", because Helium already is
   that. It has to be something Chromium can't do.

## 4. Cross-cutting observations

- **Nobody reimplements the web.** Every successful browser is either an
  engine with decades of investment or a wrapper/fork of one. That's the
  single strongest signal in this whole document.
- **The privacy differentiators live at the engine level.** Filtering can be
  an extension; *storage partitioning*, *fingerprint normalisation* and
  *network-level DNS* cannot. This is why "privacy browser" and "Electron
  app" don't coexist.
- **The UX differentiators live at the chrome level.** Nearly all of Zen's and
  Vivaldi's identity is chrome code, not engine code. This is why UX work is
  portable-ish between foundations, but privacy work is not.
- **Chromium is where compatibility is defined; Gecko is where privacy
  precedent is defined; Firefox's chrome is where UX precedent is defined.**
  Only one option sits at all three intersections.
- **Uniformity beats randomisation on the available evidence.** Brave's
  farbling deliberately randomises instead of standardising, and empirical
  comparisons of Tor-style uniformity against Brave-style randomisation find
  the randomised defence degrades under a statistical adversary. The privacy
  community's own shortlist of strong options is Firefox + RFP (Tor, Mullvad,
  LibreWolf) — Chromium appears only with farbling. Put bluntly: *the single
  capability we've chosen as our differentiator is the one Chromium has never
  shipped.*

## Sources

- Ladybird alpha announcement — <https://ladybird.org/posts/alpha/>
- Ladybird monthly newsletter, Nov 2026 — <https://ladybird.org/newsletter/2026-11-30>
- Servo project site (embedding, platform support) — <https://servo.org>
- "Building a browser using Servo" — <https://servo.org/blog/2024/09/11/building-browser/>
- Verso 0.1 writeup (embedding blockers) — <https://wusyong.github.io/posts/verso-0-1/>
- Servo monthly, Oct 2026 — <https://servo.org/blog/2026/11/25/october-in-servo>
- Firefox forks compared, 2026 (bases, platforms, features) — <https://blog.openreplay.com/firefox-forks-2026/>
- Firefox release cadence change (two-week majors, ESR 153) — <https://blog.mozilla.org/sumo/2026/08/19/firefox-new-release-cadence-and-what-to-expect/>
- WebKitGTK / system webview frontends — <https://github.com/ambroise-leclerc/WebFront/issues/253>
- Helium browser — <https://helium.computer/> · source <https://github.com/imputnet/helium>
- Helium review (ungoogled base, uBO, 2-person team, GPL-3.0) — <https://browserwall.org/browsers/helium>
- Brave fingerprinting protections (farbling) — <https://github.com/brave/brave-browser/wiki/Fingerprinting-Protections>
- Empirical comparison of uniform (Tor) vs randomised (Brave) defences — <https://dl.acm.org/doi/10.1145/3696410.3714713>
- "Only two strong options: Firefox + RFP (Mullvad/Tor)" — <https://discuss.privacyguides.net/t/is-it-possible-that-brave-has-stronger-fingerprinting-protection-than-firefox/17075>
