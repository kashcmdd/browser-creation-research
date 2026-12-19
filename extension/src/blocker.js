// Bundled blocker.
//
// The list ships with the extension (src/blocklist.js) so blocking never
// depends on Mozilla's list service. Firefox MV3 still supports blocking
// webRequest with host permissions, unlike Chromium.
//
// Scope: subresource requests only, and never on a site's own pages — a listed
// product (e.g. hotjar.com) must still work when you open its dashboard.
// User control: on/off toggle and per-site allowlist, both in the popup.

import { BLOCKLIST } from "./blocklist.js";

const domains = new Set(BLOCKLIST);
const state = {
  enabled: true,
  allow: new Set(),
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

function allowedPage(pageHost) {
  if (!pageHost) return false;
  for (const site of state.allow) {
    if (sameSite(pageHost, site)) return true;
  }
  return false;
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
      // action API unavailable
    }
  }, 250);
}

function onBeforeRequest(details) {
  if (!state.enabled) return {};

  const host = hostOf(details.url);
  if (!host) return {};

  // Don't break a site's own pages: skip when the request is first-party to
  // the page or frame that made it, or the page is allowlisted.
  const pageHost = hostOf(details.documentUrl || details.originUrl || "");
  if (sameSite(host, pageHost)) return {};
  if (allowedPage(pageHost)) return {};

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

// Load persisted settings and user additions (also used by the A/B test).
browser.storage.local
  .get({ blockerEnabled: true, blockerAllowlist: [], customBlocklist: [] })
  .then(stored => {
    state.enabled = stored.blockerEnabled !== false;
    if (Array.isArray(stored.blockerAllowlist)) {
      for (const d of stored.blockerAllowlist) {
        if (typeof d === "string" && d.trim()) state.allow.add(d.trim().toLowerCase());
      }
    }
    if (Array.isArray(stored.customBlocklist)) {
      for (const d of stored.customBlocklist) {
        if (typeof d === "string" && d.trim()) {
          domains.add(d.trim().toLowerCase());
          state.custom += 1;
        }
      }
    }
  })
  .catch(() => {});

export async function setBlockingEnabled(enabled) {
  state.enabled = Boolean(enabled);
  await browser.storage.local.set({ blockerEnabled: state.enabled });
  if (!state.enabled) {
    try {
      browser.action.setBadgeText({ text: "" });
    } catch {}
  } else {
    scheduleFlush();
  }
  return blockerState();
}

export async function allowSite(host) {
  const clean = String(host || "").trim().toLowerCase();
  if (!clean) return blockerState();
  state.allow.add(clean);
  await browser.storage.local.set({ blockerAllowlist: [...state.allow] });
  return blockerState();
}

export async function clearAllowlist() {
  state.allow.clear();
  await browser.storage.local.set({ blockerAllowlist: [] });
  return blockerState();
}

export function blockerState() {
  return {
    ready: true,
    enabled: state.enabled,
    blocked: state.blocked,
    domains: domains.size,
    custom: state.custom,
    byDomain: { ...state.byDomain },
    allowlist: [...state.allow],
  };
}
