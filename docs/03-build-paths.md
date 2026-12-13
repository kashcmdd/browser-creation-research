# 03 — Build paths

Every credible way to get from "we want a browser" to "we have a browser",
argued at its strongest, then costed against the constraints in
[01-charter.md](01-charter.md).

The paths differ mainly in **where the ownership boundary sits**:

```
                        we own the engine
                                ▲
                     F/G: Servo, Ladybird, scratch
                                │
              A: Gecko fork ────┤──── B: Chromium fork
                                │
              C: CEF embed ─────┤──── D: Qt WebEngine
                                │
                E: system webview shell
                                ▼
                       we own only the UI
```

## A. Gecko / Firefox fork

**What we own:** the chrome (HTML/CSS/JS), the defaults, the patch set, the
update channel, the whole build. The engine itself is maintained by Mozilla.

**Strongest case.** This is the only path that hits G1–G5 simultaneously:

- Native Linux + Windows from one tree (G5).
- Compatibility equal to Firefox, which is the second-largest engine and
  covers the web (G1).
- Privacy work is *reuse*, not invention: Total Cookie Protection, ETP,
  DoH, and RFP all already exist and have shipped in Tor Browser and
  Mullvad Browser (G2).
- The chrome is CSS + JS over `.xhtml`, so Zen's vertical-tabs-and-split-view
  layout and Floorp's multi-sidebar layout are achievable by a small team
  (G3).
- uBlock Origin runs unmodified — no Manifest V3 fight.

**The honest cost.** Mozilla ships a major every two weeks. Every rebase can
touch the chrome files we modified, and a fork that drifts too far stops being
mergeable. Three mitigations, in the order we'll apply them:

1. **Batch the rebase on our own schedule (~monthly)**, riding the rapid line
   rather than chasing each release, and cherry-picking security fixes in
   between. This is the chosen cadence: current on features, predictable on
   work.
2. **Push our identity into the places rebases don't touch:** a bundled
   WebExtension, `userChrome.css`-class styling, prefs, and autoConfig-style
   defaults — the techniques LibreWolf and Floorp already use — instead of
   editing `browser.xhtml` in twenty places.
3. **Keep ESR as a documented fallback.** If the monthly tax breaks the
   budget for two consecutive cycles, we swap the base to ESR and take the
   feature lag. Waterfox is the proof that this works.

**Build mechanics on `nitro`:**

```bash
# one-time
mach bootstrap --application-choice=browser
# then, for the local loop — artifact build, no linking of the engine
ac_add_options --enable-artifact-builds
ac_add_options --disable-debug
ac_add_options --enable-optimize
./mach build && ./mach run
```

An artifact build compiles only what we change and downloads the rest. Put the
object dir and cache on `/srv` (292 GB free, `riley`-owned):

```bash
export MOZ_OBJDIR=/srv/build/firefox/obj
export CCACHE_DIR=/srv/build/ccache
```

Then it fits comfortably in RAM, and a full non-LTO build becomes viable too —
slow, but no longer disk-limited. LTO/PGO remains RAM-marginal.

**Windows:** no cross-compile, and no local VM on `nitro` (no
virtualisation). A **physical Windows machine is available**, so E6 is a
local build-and-drive task. Budget ~50 GB there for MSVC + mozillabuild + obj.

**Verdict:** best fit. See [05-decision.md](05-decision.md).

## B. Chromium fork

**What we own:** same shape as A, but over a much larger, faster-moving
upstream with a weaker privacy story and a hostile extension transition.

**Strongest case.** Compatibility is perfect by definition, and the prior art
is the strongest of any path: Brave proves an in-engine ad blocker and
fingerprint farbling work commercially; Vivaldi proves a fully custom chrome
built in web tech on top of Chromium; **Helium proves a two-person team can
ship a three-platform privacy Chromium fork with its own minimal UI.** Nobody
can say this path is infeasible for a small team — it's been done twice.

**The honest cost.** Everything WordPress-scale about A, amplified:

- Full builds need ~100 GB disk — affordable on `/srv` (292 GB free), but
  RAM-bound on a 16 GiB-available box and, more importantly, a CI problem:
  our local loop degrades to "wait for the runner".
- De-Googling is an ongoing project, not a patch: ungoogled-chromium exists
  because it's hard.
- Manifest V3 removes the WebRequest blocking capability that a
  uBlock-Origin-class blocker depends on; Brave had to write `adblock-rust`
  to compensate. We'd be signing up for that.
- **The killer: Chromium has never shipped RFP.** Our chosen differentiator
  (uniform reported values) exists in Gecko because Mozilla, Tor and Mullvad
  built it over years. On Chromium we'd be implementing normalisation across
  canvas, WebGL, fonts, audio, timers, media and CSS ourselves — and Brave's
  farbling is the evidence that the people who could have done it chose the
  cheaper defence instead.

**Verdict:** viable, and less infeasible than it looks now that Helium exists
— but still dominated by A for *our* goals: same ownership shape, no
fingerprint floor, worse build economics.

## C. CEF embedding

**What we own:** everything above the content layer. Chromium renders; we
build the window, tabs, history, and policy.

**Strongest case.** Prebuilt binaries mean the build problem disappears
entirely — this is the *only* Chromium path that works on `nitro` today. It's
a stable C/C++ API with an enormous body of practice behind it (Spotify,
Steam's browser surfaces, countless desktop apps). If we want a working
prototype in a week, this is how.

**The honest cost.** We don't own the browser: no extension ecosystem unless
we build one, no storage partitioning or fingerprint normalisation beyond
what we implement ourselves at the app layer, and our privacy ceiling is
roughly "DNS + filtering + cookie policy". That's a real, visible gap against
A on G2 — the exact goal that motivated the project.

**Verdict:** the best fallback, and a useful *control* experiment (E5) to
quantify exactly how much privacy depth we'd be giving up.

## D. Qt WebEngine app

**What we own:** a Qt/QML application embedding Chromium's content layer.

**Strongest case.** The nicest native-widget toolkits (Qt 6 / QML) for
building a genuinely unusual UI, with a supported Chromium inside, LGPL
option, and good Linux + Windows story.

**The honest cost.** Same privacy ceiling as C plus Qt's own release
coupling. It's CEF with a different wrapper and a different UI language.

**Verdict:** only interesting if our UX ideas turn out to be
*native-toolkit-shaped* rather than *web-tech-shaped*. Worth one experiment
if E2 suggests the web-tech chrome is limiting.

## E. System-webview shell (Tauri / WebView2 + WebKitGTK)

**What we own:** an app window pointing at web content.

**Strongest case.** Tiny binaries, fast development, no engine build at all.

**Why it's disqualified anyway:**

- **Gate A fails.** There is no browser chrome. Tabs, history, downloads,
  permissions, extension support — all of it would be invented from scratch
  on top of a bare web view.
- **Gate C fails on the platform split.** WebView2 is the system Edge
  runtime; WebKitGTK is the system WebKit. We'd be shipping two different
  engines to two platforms, with two different bug surfaces, and rendering
  differences on every page. For an *app* that's a footnote; for a *browser*
  it's a dealbreaker.
- Privacy control is the weakest of any option.

**Verdict:** not a browser foundation. Recorded so we don't relitigate it.

## F. Servo / Verso

**What we own:** potentially the engine, in Rust.

**Strongest case.** Rust, memory-safe, designed for embedding, already
multi-platform including Windows. Verso shows a browser can be built on it,
and its author's notes are an unusually candid map of the remaining work.
Servo's own direction is explicitly "lightweight alternative for embedding
web technologies into applications", which fits a browser we control.

**The honest cost.** Compatibility is years behind Gecko/Blink. Multiprocess
isolation and sandboxing are immature (Windows especially). Pipeline gaps
(broken sites) are exactly G1. Development is small and sponsorship-funded.

**Verdict:** not a Phase 2 candidate. It *is* the right place for the
long-horizon "own the engine" research track (Q6), because it's the only
option where we could plausibly contribute engine-level work and own the
result.

## G. Ladybird

**What we own:** everything.

**Strongest case.** A real independent engine, non-profit governed, alpha and
improving fast, with its own JS engine and now multi-threaded layout. If we
joined it we'd be working at the frontier of browser engineering.

**The honest cost.** Alpha means broken sites and crashes by design, no
security posture yet, and **no Windows build**, which alone fails Gate B.

**Verdict:** learn from it, follow it, don't build a product on it in 2026.

## H. From scratch

**What we own:** everything, and we understand everything.

**Strongest case.** Total control, total understanding, no upstream
treadmill. It's the only path where the browser is unambiguously "ours" in the
sense a layperson means.

**The honest cost.** A usable browsing engine is a decade-scale effort even
with a team; Ladybird is the existence proof and it took years with
professional staffing to reach *alpha*. Under Gate A it produces nothing
shippable for a very long time.

**Verdict:** out of scope as a build path. Valuable as a **learning track**:
implementing a toy parser → style → layout → paint pipeline on the side is the
cheapest way to understand what the engines we fork are doing. That's a
sub-project, not the product.

## Summary

| Path | Owns engine | Gates | Build on nitro | Privacy ceiling | Realistic time to daily use |
|---|---|---|---|---|---|
| A. Gecko fork (rapid, batched) | No | ✅ | ✅ artifact | Highest | Months |
| B. Chromium fork | No | ✅ | ⚠️ disk yes, RAM tight | Medium (farbling) | Months, +CI dependency |
| C. CEF embed | No | ✅ | ✅ prebuilt | Medium-low | Weeks |
| D. Qt WebEngine | No | ✅ | ✅ prebuilt | Medium-low | Weeks |
| E. Webview shell | No | ❌ | ✅ | Lowest | Days |
| F. Servo/Verso | Yes | ⚠️ | ✅ | Medium | Years |
| G. Ladybird | Yes | ❌ | ✅ | High | Years |
| H. Scratch | Yes | ⚠️ | ✅ | Highest | Decade |

## Sources

- MDN / Firefox build docs: artifact builds, `mach bootstrap`
- Zen Browser and Floorp release notes (chrome customisation scope)
- Brave `adblock-rust` and Shields (in-engine filtering, farbling)
- Servo embedding docs — <https://book.servo.org>
- Verso embedding notes — <https://wusyong.github.io/posts/verso-0-1/>
- Qt WebEngine licensing and platform support — <https://doc.qt.io/qt-6/qtwebengine-overview.html>
