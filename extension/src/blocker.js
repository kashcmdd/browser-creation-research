// Bundled blocker.
//
// The list ships with the extension (src/blocklist.js) so blocking never
// depends on Mozilla's list service. Firefox MV3 still supports blocking
// webRequest with host permissions, unlike Chromium.
//
// Scope: subresource requests only, and never on a site's own pages — a listed
// product (e.g. hotjar.com) must still work when you open its dashboard.

import { BLOCKLIST } from "./blocklist.js";

const domains = new Set(BLOCKLIST);
const state = {
  blocked: 0,
  byDomain: {},
  custom: 0,
};

function hostOf(url) {
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return "";
  }
}

// Walk labels (a.b.example.com → a.b.example.com, b.example.com, example.com)
// instead of scanning every known domain. At 100k domains this is µs, not ms.
function matchHost(host) {
  let rest = host;
  while (rest) {
    if (domains.has(rest)) return rest;
    const dot = rest.indexOf(".");
    if (dot === -1) break;
    rest = rest.slice(dot + 1);
  }
  return null;
}

function sameSite(a, b) {
  if (!a || !b) return false;
  return a === b || a.endsWith(`.${b}`) || b.endsWith(`.${a}`);
}

let flushTimer = null;
function scheduleFlush() {
  if (flushTimer) return;
  flushTimer = setTimeout(() => {
    flushTimer = null;
    const total = state.blocked;
    browser.storage.session
      .set({ blockedCount: total, blockedBy: state.byDomain })
      .catch(() => {});
    try {
      browser.action.setBadgeText({ text: total ? String(total) : "" });
      browser.action.setBadgeBackgroundColor({ color: "#2C7A54" });
    } catch {
      // action API unavailable (e.g. unit context)
    }
  }, 250);
}

function onBeforeRequest(details) {
  const host = hostOf(details.url);
  if (!host) return {};

  // Don't break a site's own pages: skip when the request is first-party to
  // the page or frame that made it.
  const pageHost = hostOf(details.documentUrl || details.originUrl || "");
  if (sameSite(host, pageHost)) return {};

  const domain = matchHost(host);
  if (!domain) return {};

  state.blocked += 1;
  state.byDomain[domain] = (state.byDomain[domain] || 0) + 1;
  scheduleFlush();
  return { cancel: true };
}

// Registered synchronously at module evaluation — no await before this line.
browser.webRequest.onBeforeRequest.addListener(
  onBeforeRequest,
  {
    urls: ["<all_urls>"],
    types: [
      "image",
      "script",
      "xmlhttprequest",
      "sub_frame",
      "stylesheet",
      "font",
      "media",
      "object",
      "ping",
      "websocket",
      "other",
    ],
  },
  ["blocking"]
);

// Optional user additions (also used by the A/B test). Kept separate from the
// shipped list so a test fixture never ships as a blocked site.
browser.storage.local
  .get("customBlocklist")
  .then(({ customBlocklist }) => {
    if (!Array.isArray(customBlocklist)) return;
    for (const d of customBlocklist) {
      if (typeof d === "string" && d.trim()) {
        domains.add(d.trim().toLowerCase());
        state.custom += 1;
      }
    }
  })
  .catch(() => {});

export function blockerState() {
  return {
    ready: true,
    blocked: state.blocked,
    domains: domains.size,
    custom: state.custom,
    byDomain: state.byDomain,
  };
}
