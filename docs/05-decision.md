# 05 — Decision

The recommendation, the evidence behind it, the strongest case against it, and
the experiments that would overturn it.

## 1. Weighted matrix

Scores 1–5 against the criteria in [01-charter.md §5](01-charter.md). Weights
sum to 100; weighted score normalised to 100.

| Option | Compat (20) | Privacy (20) | UX (15) | L+W (15) | Maint (15) | TTFB (10) | Longev (5) | **Score** |
|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|--:|
| **A. Gecko / Firefox fork (ESR)** | 5 | 5 | 5 | 5 | 3 | 3 | 4 | **89.0** |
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
- **A gets 3, not 5, on maintenance.** The two-week cadence is real. The 3 is
  only defensible because of ESR and the extension/pref-first architecture.
- **B gets 4 on privacy, not 5.** Brave proves an in-engine blocker is
  possible on Chromium, but storage partitioning and fingerprint
  normalisation are things we'd build, not inherit.
- **C and D cap at 3 on privacy** because four of the seven privacy layers in
  [04 §1.2](04-privacy-ux.md) need engine control.
- **H scores high on privacy/UX and dies on compatibility and time.**
  It's the honest shape of the from-scratch trade.
- **F/G score high on longevity** — MPL/foundation governance and no
  single-vendor treadmill — and lose everything on compatibility.

## 2. Recommendation

> **Build on Gecko, as a fork of Firefox on the ESR line, with our identity
> expressed primarily as prefs, patch set, a bundled extension, and CSS/JS
> chrome — in that order.**

### The shape of the thing

```
┌─────────────────────────────────────────────┐
│  our chrome: vertical tree tabs, split view  │  CSS + JS + custom elements
│  workspaces, command palette, sidebar, theme │  (rebase-tolerant surface)
├─────────────────────────────────────────────┤
│  bundled extension: blocking, omnibox rules  │  WebExtensions API
├─────────────────────────────────────────────┤
│  prefs / policy / patch set: RFP, TCP, DoH,  │  LibreWolf-style, rebase-cheap
│  telemetry removed, no sponsored content     │
├─────────────────────────────────────────────┤
│  Gecko (ESR 153 → next ESR) — Mozilla        │  we do not fork the engine
└─────────────────────────────────────────────┘
```

### Why ESR and not rapid

Mozilla's rapid track ships a major every two weeks. A fork that chases that
spends its entire life merging. ESR gives us a **known base, security fixes
without feature churn, and a predictable annual rebase** — with the option to
cherry-pick individual upstream fixes if a specific bug matters.

Waterfox is the precedent: ESR-based, maintainable by a very small team, at
the cost of running a version behind on web features. We accept that cost
because G1 is about "sites work", not "we shipped today's CSS feature".

### What we explicitly give up

- Being on the newest web features the day Firefox is.
- The ability to change engine internals without C++/Rust work of our own.
- Anything Chromium-specific (some enterprise sites, some DRM edge cases).

### Control experiment

Option C (CEF) is not the plan, but it is the **quantified alternative**. E5
exists so that if Gecko's rebase tax turns out worse than expected, we already
know exactly what we'd trade for it.

## 3. The strongest case against, stated honestly

> "A tiny team cannot maintain a Gecko fork. Firefox's chrome is the least
> stable part of the tree — Mozilla has spent years *removing* customisation
> surface. You'll spend your time re-applying a 4,000-line patch set to a
> browser you don't control, and the moment you fall behind an ESR EOL you're
> shipping known-vulnerable code. CEF gives you the same UX freedom, a
> prebuilt engine, and you never merge anything."

This is a serious objection, not a straw man. Three responses, in order of
strength:

1. **The objection prices the wrong work.** It assumes our identity lives in
   patches. If it lives in a bundled extension + prefs + CSS, a rebase is
   mostly "does the extension API still exist" — and WebExtensions is the one
   Firefox surface Mozilla has consistently *kept*. E2 tests exactly this by
   forcing a rebase and counting conflicts.
2. **If the objection wins, C wins** — and the matrix says that's a 9-point
   difference, not a catastrophe. That's why E5 runs in parallel rather than
   after.
3. **The UX freedom claim is half true.** CEF gives unlimited UI freedom but
   a *capped* privacy ceiling, and privacy is half our reason for existing.
   The objection silently drops G2.

**Dissent recorded:** if we conclude after Phase 2 that the rebase tax exceeds
~2 days per month, the recommendation flips to C, and the privacy plan
degrades to app-layer filtering + DNS + cookie policy. That is an acceptable
product, but it is a different one, and we should say so out loud rather than
pretend the ceiling is the same.

## 4. Experiments

Each has a pass/fail so "it felt fine" isn't the result.

| ID | Experiment | Pass criteria |
|---|---|---|
| **E1** | `mach bootstrap --application-choice=browser` + artifact build + `mach run` on `nitro`, object dir on `/srv` | Runnable build in one working day; < 25 GB on `/srv`; incremental rebuild < 10 min |
| **E2** | Implement vertical tree tabs + command palette as chrome changes, then re-apply the diff onto a newer ESR point release | Rebase under 2 h, < 200 conflict lines, no engine-C++ edits |
| **E3** | Port the LibreWolf-style privacy baseline (prefs/patch), run P1–P8 | All 8 pass |
| **E4** | Bundle a blocking extension; verify it works with no network and makes no remote calls | Works offline; P1 still passes |
| **E5** | Minimal tabbed CEF shell, run P1–P8 and U1–U5 as a control | Deliverable is the *numbers*, not a pass |
| **E6** | Windows build + install path (CI or physical Windows machine) | Reproducible Windows artifact we can install and drive for a day |

E1, E2, E4 are the ones that can kill the recommendation. E3 is expected to
succeed (LibreWolf exists). E5 is insurance. E6 is the gate nobody should
skip.

## 5. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Rebase debt grows past sustainable | Medium | High | ESR base, extension/pref-first, E2 rebase simulation, annual rebase budget |
| R2 | No viable Windows build loop | **High** | High | CI **or** a physical Windows machine — local VM ruled out (no KVM/`vmx` on `nitro`); treat E6 as a gate, not a task |
| R3 | We sit on an ESR past EOL and ship known vulnerabilities | Medium | **Critical** | Track ESR EOL dates; rebase before EOL; if we can't, we must own patch backports |
| R4 | Mozilla removes more chrome customisation surface | Medium | Medium | Prefer WebExtensions over internal APIs; keep CEF contingency (E5) warm |
| R5 | RFP breakage makes daily use painful | Medium | Medium | Per-site exception; documented setting; farbling as fallback |
| R6 | Scope creep into engine building | Medium | Medium | Charter non-goal; engine work lives in a separate research track (Q6) |
| R7 | Fingerprint "uniqueness" from being a fork | Medium | Medium | Report as Firefox in UA (as LibreWolf/Zen do); test with P8 |

## 6. Not decided here

- **Language/stack for the chrome code.** Follows from A: JS/TS + CSS, with
  Rust/C++ only if we touch engine-adjacent code. Confirm in E2.
- **Name, branding, update infrastructure.** Irrelevant until there's a build
  worth updating.
- **Whether we ever move to Servo.** Tracked as Q6; revisit when Servo's
  multiprocess/sandbox story lands on Windows and compatibility closes the gap.

## 7. Next actions

1. Run **E1** on `nitro` and write the results into this doc as a dated entry.
2. Settle **R2** (Windows loop) — it's the only blocker with no fallback.
3. Run **E2** as a spike branch, not in `main`.
4. Only then start the chrome implementation for real.

## Change log

Append-only. Decisions change by adding an entry, not by rewriting history.

| Date | Change | Why |
|---|---|---|
| 2026-12-13 | Initial decision: Gecko/ESR fork recommended; CEF as quantified fallback | Phase 1 research complete; see docs 02–04 |
