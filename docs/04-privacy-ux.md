# 04 — Privacy and UX requirements

Turning the two differentiators (G2, G3) into statements we can actually test
against a candidate build. If a foundation can't satisfy these, it's the wrong
foundation — regardless of how pleasant it is to build on.

## Part 1 — Privacy

### 1.1 Threat model (what we defend against)

| In scope | Out of scope |
|---|---|
| Cross-site tracking via cookies, storage, redirects | A global passive adversary |
| Browser fingerprinting (canvas, fonts, screen, timing) | Malware already on the device |
| Silent telemetry and "studies" phoning home | Network-level correlation by the ISP (we can mitigate, not solve) |
| Sponsored/partner content injected into the UI | Anonymity (that's Tor's job, not ours) |
| Third-party requests following you between sites | Legal coercion of a service provider |

This is deliberately the **Tor Browser / Mullvad / LibreWolf** threat model,
not the **Tor network** model. It means we get to reuse shipped code.

### 1.2 The layers, and who owns them

| Layer | Mechanism | Reusable implementations | Needs engine control? |
|---|---|---|---|
| Requests | Filter lists (ABP / uBO syntax), per-site rules | uBO, `adblock-rust`, Brave's lists | No — extension or app layer works |
| Cookies | Third-party cookie blocking, Total Cookie Protection | Gecko TCP, Chromium's equivalent | **Yes** for full partitioning |
| Storage | Per-top-level-site partitioning of storage, cache, JS heaps | Gecko's partitioning | **Yes** |
| Fingerprint | RFP normalisation *or* farbling *or* letterboxing | Gecko RFP (Tor/Mullvad), Brave farbling | **Yes** |
| Network | DoH/DoT, ECH, HTTPS-only, referrer trimming | Gecko DoH, Firefox ECH | Partly |
| Telemetry | Compile out, or no-op the reporting endpoints | LibreWolf's patch set | Yes (build-level) |
| UI content | No sponsored tiles, no "recommended" feeds | LibreWolf / ungoogled defaults | Yes (chrome) |

**The conclusion that drives the decision:** four of the seven rows require
engine-level control. That's what rules out a webview shell and caps a CEF
build at "medium-low". It's also why the privacy goal and the "own a real
browser" goal point at the same answer.

### 1.3 Fingerprint strategy — pick one, deliberately

| Strategy | How it works | Cost | Precedent |
|---|---|---|---|
| **RFP** (Resist Fingerprinting) | Make every user report identical values; force UTC timezone, light theme, fixed sizes | Breaks some sites and some legit features; visible to the user | Tor Browser, LibreWolf, Mullvad |
| **Farbling** | Report slightly randomised values per session/site | Weaker against a determined fingerprinter, invisible to user | Brave |
| **Letterboxing** | Fixed content viewport with margins, so window size leaks nothing | Wasted pixels; looks odd | Tor Browser |
| **Nothing / toggles** | Ship the engine default | Site-compatible, weak | Stock Firefox |

Recommended starting point: **RFP on by default, per-site exemption, plus
letterboxing**. That's the Tor/Mullvad posture and it's the strongest shipped
option.

**Why not farbling** (Brave's approach, and the only thing Chromium offers):
randomising each reported value per session is invisible to users and breaks
nothing, but it is deliberately a weaker defence — it gives an attacker a
consistent *distribution* to average out, whereas uniformity gives them one
value and no signal. Empirical work comparing Tor-style uniformity against
Brave-style randomisation finds the randomised defence degrades against a
statistical adversary, and the privacy community's strong-options shortlist is
Firefox + RFP, not Chromium + farbling.

Farbling stays available as a per-profile fallback if RFP's breakage proves
unacceptable in daily use. It is a *setting*, not an architecture, so we can
revisit it — but it is not the default and it is not the claim we make.

> Q3 answered: RFP + letterboxing by default; farbling as the escape hatch.

### 1.4 Acceptance tests

| ID | Requirement | Test | Pass |
|---|---|---|---|
| P1 | No unsolicited network calls from a fresh profile beyond page loads and update checks | packet capture on a 10-minute idle session; compare against stock Firefox | Zero calls to telemetry/studies/sponsored endpoints |
| P2 | Third-party cookies partitioned per top-level site | two sites setting the same cookie; verify isolation | No cross-site read |
| P3 | Tracker blocking on by default | load a top-1000 tracker test set | ≥ stock uBO default lists' block rate |
| P4 | Fingerprint resistance at RFP level | Cover Your Tracks + a JS fingerprint harness + CreepJS | "Strong" / randomised subset identical to Tor Browser's profile |
| P5 | Window size leaks nothing | resize probe from a page | Content viewport quantised by letterboxing |
| P6 | DoH enabled, no plaintext DNS fallback | force a resolution, capture port 53 | No plaintext egress |
| P7 | No sponsored content anywhere in the chrome | inspect new-tab page, search suggestions, update UI | None present |
| P8 | Clean profile is not identifiable as *our* browser | UA, TLS fingerprint, feature set vs stock | Plausible as Firefox, or deliberately generic |
| P9 | Fingerprint normalisation happens in the engine, not via injected JS | inspect how values are produced | No JS/CSS injection-based spoofing on the fingerprint path |
| P10 | Beats the baseline (Brave Shields + Helium defaults) on blocking and fingerprinting | same harness run against Brave and Helium | Better on both, or explicitly documented where not |

P8 matters more than it looks: a fork that advertises itself in the UA is
*fingerprintable by definition*, which is why LibreWolf-class browsers tell
sites they're Firefox. Zen and Floorp do the same.

P9 is the requirement that quietly rules out the embedding paths. Spoofing
`navigator`, canvas and media from injected JS is itself a detectable signal,
and it can't touch TLS, CSS media queries, or timing. Normalisation has to
happen where the value is produced — which means engine-level, which means
forking a browser, not wrapping one.

P10 keeps us honest about the actual bar. It is not "better than stock
Firefox"; it is "better than what we use today", which is Brave and Helium.

## Part 2 — Custom UX / workflow

### 2.1 What "custom UX" should mean for us

Not "a different colour scheme". The goal is a browser whose *navigation
model* fits how we work. Candidate features, ranked by expected value:

| # | Feature | Why it earns its place |
|---|---|---|
| U1 | **Vertical, tree-structured tabs** | Scales past ~20 tabs; the single biggest workflow upgrade |
| U2 | **Split view / tiling of tabs** | Compare, read, and work on pages side by side without a WM |
| U3 | **Workspaces / named sessions** | Containers that bundle tabs *plus* storage isolation — privacy and workflow in one |
| U4 | **Command palette** | Every action reachable by keyboard, discoverable by search |
| U5 | **Sidebar as a first-class surface** | Panels, history, downloads, notes persist next to content |
| U6 | **Tab suspension / aggressive memory control** | Makes 100-tab working sets viable |
| U7 | **Search/omnibox behaviour we control** | Bangs, prefix routing, local results, no remote suggestions by default |
| U8 | **Theming as data, not code** | A theme file, not a recompile |
| U9 | **Both tab modes, first-class** | Vertical (tree) *and* horizontal top bar, switched by preference — not one hidden behind a flag |
| U10 | **Assistant sidebar, read-only first** | Summarise, explain, find-in-page, then actions later; requirements in [06](06-ai-surface.md) |

Notably, **U1–U5 and U8 are exactly what Zen and Floorp do on Gecko**, and
they're the strongest argument that the UX goal is achievable without owning
the engine. U6 is an engine capability (Firefox has tab unloading; we'd tune
it). U3 being tied to storage isolation is why UX and privacy converge on the
same foundation.

### 2.2 Where the chrome code lives, per foundation

| Foundation | Chrome substrate | How custom can it get | Rebase survival |
|---|---|---|---|
| Gecko fork | `browser.xhtml` + CSS + JS + custom elements | Very — Zen/Floorp are the proof | Fair if we prefer extensions/prefs/CSS over deep markup edits |
| Chromium fork | Views toolkit, or our own HTML layer (Vivaldi-style) | Very, at the cost of binding to internal APIs | Poor |
| CEF / Qt | Any UI we like (this is the easy part) | Very | N/A — we own it |
| Webview shell | Any UI we like | Very | N/A |

**Design rule:** keep the chrome as *data and CSS* over a small JS action
layer, and keep behaviour in a bundled extension wherever the platform allows.
Anything we can do without patching engine-adjacent files is work that
survives a rebase for free. This is the answer to Q2 and it's the main
engineering discipline the project needs.

### 2.3 Acceptance tests

| ID | Requirement | Test |
|---|---|---|
| U1 | Vertical tree tabs with drag-reparenting | manual checklist |
| U2 | Two panes, independently navigable | manual checklist |
| U3 | A workspace isolates cookies/storage from another workspace | same test as P2 |
| U4 | Any action reachable via palette | every menu item has a palette entry |
| U5 | Sidebar hosts at least history, downloads, and a notes panel | manual checklist |
| U6 | 100 tabs, 8 GB machine, under 4 GB RSS | measure |
| U7 | Zero remote requests for omnibox in default config | packet capture while typing |
| U8 | A theme change requires no rebuild | swap a file, restart, observe |
| U9 | Tab mode switches live, both survive restart | toggle vertical ↔ top; restart; observe |
| U10 | AI panel absent and inert on a fresh profile | inspect UI; packet capture; see A1 in [06](06-ai-surface.md) |

### 2.4 The AI surface

The AI panel, the homepage and both tab modes are deliberately designed to be
**extension + CSS work**, not engine work:

- vertical/top tabs are native preferences (`sidebar.verticalTabs`,
  `sidebar.revamp`) plus styling;
- the assistant is a `sidebar_action` panel;
- the homepage is a `newtab` override.

That matters for two reasons. It keeps the monthly rebase cheap, and it means
**AI can be removed entirely without touching core browsing** (requirement A8
in [06](06-ai-surface.md)). The privacy requirements for that surface live in
doc 06, because they're stricter than the browser's general ones: BYO key,
keyring storage, per-message egress consent, and prompt injection as a
first-class threat.

## Part 3 — The tension to watch

Privacy and UX pull against each other in exactly one place: **fingerprint
protection makes the browser look the same for everyone, and "the same for
everyone" is the opposite of "a browser shaped around my workflow".** RFP
forcing a light theme and a fixed window size is a concrete collision with
U8 and U1.

Resolutions, in order of preference:

1. Keep RFP's *reported* values standardised while letting our own UI be
   whatever we want — the chrome is not what pages can see.
2. Expose letterboxing and theme as per-profile settings, clearly labelled as
   a privacy tradeoff, with the private profile as the default.
3. Never silently weaken RFP for aesthetics. If a late-night styling idea
   needs it, the styling idea loses.

## Sources

- Tor Browser fingerprinting protections (RFP, letterboxing) — <https://support.torproject.org/tbb/tbb-anti-fingerprinting/>
- Brave fingerprint farbling — <https://brave.com/privacy-updates/4-fingerprinting-defenses-2.0/>
- LibreWolf defaults and RFP tradeoffs — <https://librewolf.net/docs/faq/>
- Firefox Total Cookie Protection / ETP — Mozilla support docs
- Firefox tab unloading — <https://wiki.mozilla.org/Platform/Storage/UnloadTabs>
- Uniform vs randomised fingerprint defence (empirical) — <https://dl.acm.org/doi/10.1145/3696410.3714713>
- Helium (ungoogled-chromium base, bundled uBO, minimal UI) — <https://github.com/imputnet/helium>
