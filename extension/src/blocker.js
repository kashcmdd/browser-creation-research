// Bundled blocker.
//
// The list ships with the extension (src/blocklist.json) so blocking never
// depends on Mozilla's list service. Firefox MV3 still supports blocking
// webRequest with host permissions, unlike Chromium.
//
// Scope: subresource requests only. Navigation is left alone so a blocked
// host cannot take the whole page down.

const state = {
  blocked: 0,
  domains: new Set(),
  ready: false,
  byDomain: {},
};

function hostOf(url) {
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return "";
  }
}

function match(host) {
  for (const domain of state.domains) {
    if (host === domain || host.endsWith(`.${domain}`)) return domain;
  }
  return null;
}

function onBeforeRequest(details) {
  const domain = match(hostOf(details.url));
  if (!domain) return {};

  state.blocked += 1;
  state.byDomain[domain] = (state.byDomain[domain] || 0) + 1;
  browser.storage.session
    .set({ blockedCount: state.blocked, blockedBy: state.byDomain })
    .catch(() => {});

  return { cancel: true };
}

export async function startBlocker() {
  if (state.ready) return state;

  const response = await fetch(browser.runtime.getURL("src/blocklist.json"));
  const data = await response.json();
  for (const domain of data.domains) state.domains.add(domain.toLowerCase());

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

  state.ready = true;
  return state;
}

export function blockerState() {
  return {
    ready: state.ready,
    blocked: state.blocked,
    domains: state.domains.size,
    byDomain: state.byDomain,
  };
}
