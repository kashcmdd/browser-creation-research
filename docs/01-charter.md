# 01 — Charter

What we're building, what we're deliberately not building, and the rules for
choosing a foundation.

## 1. Problem statement

We want a desktop browser, on Linux and Windows, that is:

1. **Private by default** — no telemetry that isn't explicitly opted into,
   strong tracker blocking, and meaningful resistance to fingerprinting, not
   just a list of toggles buried in settings.
2. **Shaped around our workflow** — the chrome, navigation model, tab
   handling and command surface serve how we actually work, instead of
   inheriting a design tuned for mass-market users.
3. **Ours to maintain** — we control the update channel, the defaults, and
   the code we ship. Not "a repackaged installer for someone else's binary".

## 2. Goals (ranked)

| # | Goal | Why it's ranked here |
|---|---|---|
| G1 | Real web compatibility | A browser that breaks sites is unusable; nothing else matters if this fails |
| G2 | Privacy control we can verify | This is the differentiating goal, so we need depth, not a checklist |
| G3 | Deep UX control | Second differentiator, and the part most likely to be *ours* |
| G4 | Sustainable maintenance | A fork we can't rebase is a dead end in 6 months |
| G5 | Linux + Windows parity | Both are in scope; no "one platform is a second-class citizen" |
| G6 | An AI assistant that never weakens privacy | Bring-your-own key, off by default, no page uploads without consent. Enabled by G3's architecture, not bolted on — see [06-ai-surface.md](06-ai-surface.md) |

## 3. Non-goals (for now)

- **Mobile** (Android/iOS). Different engine constraints, store rules, and no
  shared chrome code. Revisit only after desktop ships.
- **macOS**. Excluded by the platform decision, not by technical dislike.
- **Writing a rendering engine.** Explicitly not a Phase 1–3 goal. It is
  documented as a long-horizon research track only (see
  [03-build-paths.md §F](03-build-paths.md)).
- **Anonymity / Tor-grade threat model.** Privacy here means
  anti-tracking and fingerprint resistance for normal browsing. Anonymity
  against a global adversary is a different, much heavier product.
- **A browser for other people.** No distribution, marketing, or support
  burden until it's usable by us daily.
- **A bundled AI subscription.** BYO key only: no provider account of ours,
  no proxy, no default model, no AI that is load-bearing for core browsing.
- **Autonomous agents.** AI actions ship read-only first; anything that
  clicks, types or submits is confirmed and revocable ([06](06-ai-surface.md)).

## 4. Constraints

### Team and time

- **2–3 days/week** of focused work. Enough for a batched rebase plus real
  chrome work; not enough for engine maintenance, and not enough to stumble.
- Audience: **us first, others later**. Nothing needs signing or distribution
  yet, but no decision should be one we'd have to unmake to ship later —
  update channel, prefs layout and branding are designed as if they'll ship.

### Cadence decision (2026-12-13)

- Base on the **rapid** line, not ESR: rebase **batched on our own schedule**
  (~monthly), cherry-pick security fixes in between.
- ESR remains the documented fallback — it is a base swap, not an
  architecture change, so it can be taken later without redoing the chrome.
- Consequence: the monthly rebase is now the project's single largest
  recurring cost, and E2 measures it directly.

### What we must beat (the actual baseline)

Our daily drivers are **Brave** and **Helium**. That's the bar, not stock
Firefox.

| Capability | Brave | Helium | Our target |
|---|---|---|---|
| Ad/tracker blocking | Shields (`adblock-rust` + filter lists) | uBO bundled, lists on by default | uBO-grade or better |
| Fingerprinting | Farbling (per-session randomisation) | Chromium defaults | **RFP (uniformity)** |
| Telemetry | Opt-in | Stripped (ungoogled base) | Stripped |
| UI | Near-stock Chromium | Minimal, clean | Minimal, with vertical **and** top tab modes |
| AI assistant | Leo (built-in, cloud, opt-in) | None | BYO key, off by default, local-capable |
| Platforms | Win/mac/Linux | Win/mac/Linux | Linux + Win |

The gap we're aiming at is the last row of fingerprinting: **no shipping
browser pairs RFP-grade uniformity with a restructured chrome.** Tor and
Mullvad have the privacy and stock UI; Zen and Floorp have the UX and
Firefox's privacy posture; Brave and Helium have the engine economics and
farbling; Comet has an assistant and a cloud account. The intersection —
private, minimal, workflow-shaped, BYO-key — is empty, and that's the product.

### Hardware / build environment

The only build host is `nitro`: i5-11400H (12 threads), 23 GiB RAM
(~16 GiB available). Disk is split across two LVs:

| Mount | Size | Free | Role |
|---|---|---|---|
| `/` (`ubuntu-vg-ubuntu-lv`) | 98 GB | 61 GB | OS, repos, small artifacts |
| `/srv` (`ubuntu-vg-srv`) | 331 GB | 292 GB | **build trees, object dirs, caches** |

**Disk is not the constraint; RAM is.** Builds must target `/srv` (it's
`riley`-owned, so no sudo needed) rather than `$HOME` or `/tmp`.

| Workload | Feasible on nitro? |
|---|---|
| Firefox **artifact build** (compile only our changed C++/Rust, no link) | Yes — recommended default. Object dir on `/srv` |
| Firefox full build, LTO off, `-j8` | Yes, slowly; ~16 GiB RAM is the limit, not disk |
| Firefox full build with LTO/PGO | Marginal — RAM-bound during link; not the default loop |
| Chromium full build | Technically yes now (292 GB on `/srv`), but RAM-bound and dominated by maintenance, not bytes |
| Windows builds | **Yes** — a physical Windows machine exists (resolved 2026-12-13) |
| Windows VM on `nitro` | No — no `/dev/kvm`, no `vmx`, no qemu |
| Any cross-compile to Windows | Not realistic for either engine |

> **Windows is the owner's main machine.** Builds for Windows are produced and
> driven there, which also means it's the real dogfooding target — builds get
> exercised on the machine we actually use, not on a spare box.
>
> `nitro` still cannot host a Windows VM (no virtualisation), which doesn't
> matter now but rules out throwaway test boxes.
>
> Action: nothing blocking. Confirm MSVC + mozillabuild install on the main
> machine when E6 starts; budget ~50 GB free there.

### Operational

- `riley` is not in the `docker` group and `sudo` needs a password.
- No automatic image updater on the host; anything we deploy is pinned by hand.

## 5. Decision criteria and weights

The matrix in [05-decision.md](05-decision.md) scores every option 1–5 on
these. Weights sum to 100.

| Criterion | Weight | What a 5 looks like |
|---|---|---|
| Web compatibility | 20 | Sites work as they do in Chrome/Firefox today |
| Privacy control depth | 20 | Can change network, storage, and fingerprint behaviour at the engine level |
| UX control depth | 15 | Can restructure chrome, tabs, and commands without fighting the toolkit |
| Linux + Windows coverage | 15 | First-class builds on both from one codebase |
| Maintenance burden | 15 | Upstream churn is absorbable by a tiny team |
| Time to first working build | 10 | A runnable browser in days, not quarters |
| Longevity / licensing | 5 | Governance and license won't pull the rug out |

### Hard gates

An option is disqualified regardless of score if it fails any of:

- **Gate A** — ships a real browser UI (tabs, address bar, history) we
  control, not an app shell that has to invent one.
- **Gate B** — supports Linux *and* Windows.
- **Gate C** — is not dependent on a single vendor's proprietary runtime
  that we can't rebuild.

## 6. Open questions

Tracked here, resolved in the docs they belong to.

| # | Question | Owner doc |
|---|---|---|
| Q1 | Is Gecko's two-week release cadence compatible with a tiny fork? | 03, 05 |
| Q2 | Can we isolate our UI work so it survives rebases? | 03 |
| Q3 | Which fingerprinting defence do we actually adopt (RFP, farbling, letterboxing, or a blend)? | 04 |
| Q4 | Do we need the extension ecosystem, or can built-ins replace it? | 04 |
| Q5 | What is the cheapest honest Windows build+test loop? | 03, 05 |
| Q6 | Is there a defensible "own the engine" path that isn't a decade? | 03 §F |

## 7. Definition of done (Phase 1)

- [ ] Landscape documented with sources (02)
- [ ] Every build path argued at its strongest (03)
- [ ] Privacy and UX requirements written as testable statements (04)
- [ ] Weighted decision recorded with dissent noted (05)
- [ ] Experiments E1–E4 specified with pass/fail criteria (05)
