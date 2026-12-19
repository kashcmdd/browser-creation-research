const $ = id => document.getElementById(id);

let pageHost = "";

async function activeHost() {
  try {
    const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
    return tab?.url ? new URL(tab.url).hostname.toLowerCase() : "";
  } catch {
    return "";
  }
}

function render(state) {
  $("count").textContent = String(state.blocked || 0);
  $("total").textContent = state.domains ? `this session · ${state.domains} domains` : "";
  $("enabled").checked = state.enabled !== false;
  $("allowed").textContent = state.allowlist?.includes(pageHost) ? "allowed here" : "";
  $("note").textContent = state.custom ? `${state.custom} user-added domain(s).` : "";

  const list = $("byDomain");
  list.replaceChildren();
  for (const [domain, count] of Object.entries(state.byDomain || {}).slice(0, 5)) {
    const li = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = domain;
    const n = document.createElement("b");
    n.textContent = String(count);
    li.append(name, n);
    list.append(li);
  }
}

async function refresh() {
  const state = await browser.runtime.sendMessage({ type: "blocker" });
  render(state || {});
}

$("enabled").addEventListener("change", async () => {
  const state = await browser.runtime.sendMessage({
    type: "blocker-set-enabled",
    enabled: $("enabled").checked,
  });
  render(state);
});

$("allow").addEventListener("click", async () => {
  if (!pageHost) return;
  const state = await browser.runtime.sendMessage({ type: "blocker-allow-site", host: pageHost });
  render(state);
});

(async () => {
  pageHost = await activeHost();
  await refresh();
})();
