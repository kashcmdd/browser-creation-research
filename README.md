<img src="assets/icon.svg" width="64" height="64" alt="">

# Browser creation / Research

Research repo for building our own browser: study how the existing browsers
are actually built, pick a foundation we can defend, then build on it.

## Direction

Decided 2026-12-13:

| Question | Answer |
|---|---|
| Build strategy | **Research first, then decide** |
| Primary goals | **Privacy / anti-tracking** + **custom UX / workflow** |
| Platforms | **Linux + Windows** desktop |
| Engine cadence | **Rapid line, batched rebase (~monthly)**; ESR as fallback |
| Baseline to beat | **Brave + Helium** (our current daily drivers) |
| Time budget | **2–3 days/week** |
| Audience | **Us first**, built so it could ship later |
| Chrome shape | **Minimal (Helium-like)**; vertical **and** top tab modes |
| AI | **BYO key, off by default**, Comet-style newtab + assistant sidebar |
| Updates | **Self-hosted on the homelab** |

The wedge, in one line: *RFP-grade fingerprint uniformity plus a
workflow-shaped chrome is an empty intersection* — Tor/Mullvad have the
privacy, Zen/Floorp have the UX, Brave/Helium have the engine economics.

"Own browser" here means: we own the chrome, the defaults, the privacy
pipeline and the update path. It does **not** (yet) mean we own a rendering
engine — see [docs/03-build-paths.md](docs/03-build-paths.md) for why that's a separate,
much larger bet.

## Status: Phase 1 — research

```
Phase 1  Research          <- we are here
  1.1  Landscape of engines and browser products
  1.2  Build paths and what each one costs us
  1.3  Privacy + custom-UX design space
  1.4  Weighted decision + validation experiments
Phase 2  Validation spikes  (build the candidate, prove the risky parts)
Phase 3  Product build
```

Phase 1 is done when the decision in
[docs/05-decision.md](docs/05-decision.md) is either accepted or overturned
with evidence, and experiments E1–E4 have results.

## Docs

| Doc | What it answers |
|---|---|
| [docs/01-charter.md](docs/01-charter.md) | Goals, non-goals, constraints, how we'll judge options |
| [docs/02-landscape.md](docs/02-landscape.md) | Every credible engine and the browsers built on them |
| [docs/03-build-paths.md](docs/03-build-paths.md) | Fork vs embed vs from-scratch, costed for Linux + Windows |
| [docs/04-privacy-ux.md](docs/04-privacy-ux.md) | What "private" and "great workflow" actually require |
| [docs/05-decision.md](docs/05-decision.md) | Weighted matrix, recommendation, experiments, risks |
| [docs/06-ai-surface.md](docs/06-ai-surface.md) | AI assistant requirements: keys, egress, prompt injection, homepage |
| [docs/07-build-runbook.md](docs/07-build-runbook.md) | E1: toolchain, source, build, run, and the numbers |
| [docs/08-full-build-signing.md](docs/08-full-build-signing.md) | Plan for a full (non-artifact) build, Canon binary identity, Authenticode/GPG signing, provenance |
| [docs/09-captive-portal-plan.md](docs/09-captive-portal-plan.md) | Open plan: self-hosted captive-portal 204 endpoint, Tailscale serve path, HTTPS-Only edge cases |
| [e6/](e6/README.md) | E6: the Windows build kit and report template |
| [extension/](extension/README.md) | The AI surface as a loadable WebExtension (E8 skeleton) |

## Ground rules for this repo

- **Claims carry a source or a `> unverified` marker.** Findings that matter
  get a link; guesses get flagged.
- **Research notes are append-only.** Decisions change via a new dated entry,
  not by quietly rewriting the old one.
- **The recommendation must survive an honest attempt to kill it.** Every
  option gets its strongest case written down in `docs/03-build-paths.md`.
