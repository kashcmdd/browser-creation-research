# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Greenfield for this surface: self-contained static HTML/CSS comps for design
exploration. The shipping chrome is Firefox chrome (XHTML + CSS + JS), with the
AI surface as a bundled WebExtension — see `docs/03-build-paths.md` and
`extension/`. No framework, no build step.

## Users

One primary user: a technical owner working 2–3 days/week on this project, on
Linux (`nitro`) and Windows (main machine). They currently daily-drive Brave
and Helium. *(Inferred from `docs/01-charter.md` and the owner's answers, not
from observed usage.)* Other users are explicitly out of scope for the next
year, though decisions are made so the browser could ship later.

## Product Purpose

A desktop browser that is private by default and shaped around the owner's
workflow. Success means the owner switches to it as a daily driver and stops
needing Brave or Helium.

## Positioning

RFP-grade fingerprint uniformity *plus* a restructured chrome is an empty
intersection. Tor/Mullvad have the privacy and stock UI; Zen/Floorp have the UX
and Firefox's privacy posture; Brave/Helium have the engine economics and
farbling (a deliberately weaker defence). No shipping browser combines them.

## Operating Context

- Dogfooded on the owner's two machines; Linux is the build host.
- Built as a Firefox (Gecko) fork, rebased monthly against rapid releases.
- The AI assistant is a removable extension layer, not core chrome.
- Providers are bring-your-own-key: OpenAI-compatible endpoints, OpenCode Go,
  DeepSeek, gateways, and local Ollama / LM Studio / llama.cpp.
- Updates are self-hosted from the owner's homelab.

## Capabilities and Constraints

Confirmed:

- Minimal, content-first chrome; **vertical and top tab modes both first-class**.
- Split view, workspaces, command palette, sidebar assistant, custom new tab.
- Privacy: RFP + letterboxing by default, Total Cookie Protection, DoH, no
  telemetry, no sponsored content.
- AI off until configured; page content opt-in per message; actions ship last.
- Linux + Windows. **Must work across resolutions**, from narrow windows to
  wide ones, including high-DPI and 100–200% zoom.
- No default cloud AI, no provider account of ours, no proxy.

Undecided: product name (comps use a neutral placeholder), branding, icon.

## Brand Commitments

- **Conventional by explicit choice (2026-12-13).** The owner rejected all four
  world-derived directions — museum wayfinding (the assigned roll), library
  catalogue, dark-first console, lexicon — and took the standing exit. The
  browser must read as a working product of its category, not as an artifact of
  any world. No irony, no smuggled quirk.
- **Craft bar: Helium and Brave.** Restraint is the identity; execution is the
  differentiator. Any distinctive character lives in precision, state design
  and copy, never in ornament or theme.
- The earlier behaviour reference stands: Helium-style minimalism with vertical
  *and* top tab modes, plus a Comet-like home. That is behaviour, not styling.

## Evidence on Hand

- `docs/` — charter, landscape, build paths, privacy/UX requirements, decision.
- `extension/` — working AI surface with provider presets.
- `docs/07-build-runbook.md` — measured build numbers (27 s build, 4 s
  incremental).
- No real users, usage data, testimonials, or benchmarks exist. Future work
  must not fabricate them.

## Product Principles

1. The page is the product; chrome recedes until you need it.
2. Privacy is a floor, not a toggle.
3. Every action is keyboard-reachable and visibly confirmed.
4. Nothing load-bearing may be removable-only-in-theory: AI can be deleted
   without touching core browsing.
5. Current within a month, not bleeding edge.

## Accessibility & Inclusion

No formal standard recorded. *(Inferred)* Keyboard-first operation, visible
focus, AA contrast, and legibility at 100–200% zoom are required by the way the
owner works.
