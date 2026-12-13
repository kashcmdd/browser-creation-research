const $ = (id) => document.getElementById(id);

const el = {
  provider: $("provider"),
  toggleSettings: $("toggle-settings"),
  settings: $("settings"),
  baseUrl: $("base-url"),
  model: $("model"),
  apiKey: $("api-key"),
  keyState: $("key-state"),
  settingsNote: $("settings-note"),
  saveKey: $("save-key"),
  clearKey: $("clear-key"),
  loadModels: $("load-models"),
  log: $("log"),
  ctxPage: $("ctx-page"),
  ctxSelection: $("ctx-selection"),
  prompt: $("prompt"),
  send: $("send"),
  cancel: $("cancel"),
};

let presets = {};
let config = { provider: "", baseUrl: "", model: "", hasKey: false };
let port = null;
let current = null;

function say(text, kind = "") {
  document.getElementById("empty")?.remove();
  const node = document.createElement("div");
  node.className = `msg ${kind}`.trim();
  node.textContent = text;
  el.log.append(node);
  el.log.scrollTop = el.log.scrollHeight;
  return node;
}

function refreshKeyState() {
  const preset = presets[config.provider] || {};
  el.keyState.textContent = preset.needsKey
    ? config.hasKey
      ? "saved for this session"
      : "required"
    : "not needed for local endpoints";
  el.settingsNote.textContent = preset.note || "";
  el.baseUrl.placeholder = preset.baseUrl || "https://…/v1";
  el.model.placeholder = preset.defaultModel || "model id";
}

async function loadConfig() {
  config = await browser.runtime.sendMessage({ type: "config" });
  el.baseUrl.value = config.baseUrl || "";
  el.model.value = config.model || "";
  refreshKeyState();
}

async function boot() {
  presets = await browser.runtime.sendMessage({ type: "presets" });

  for (const [id, preset] of Object.entries(presets)) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = preset.label;
    el.provider.append(option);
  }

  await loadConfig();
  el.provider.value = config.provider || "";

  if (!config.provider) {
    el.settings.hidden = false;
    say("No provider configured. Pick one and add a key.", "notice");
  }
}

el.provider.addEventListener("change", async () => {
  config = await browser.runtime.sendMessage({
    type: "set-config",
    patch: { provider: el.provider.value, baseUrl: "", model: "" },
  });
  el.baseUrl.value = "";
  el.model.value = "";
  refreshKeyState();
});

el.toggleSettings.addEventListener("click", () => {
  el.settings.hidden = !el.settings.hidden;
});

el.saveKey.addEventListener("click", async () => {
  const key = el.apiKey.value.trim();
  if (!key) return;
  await browser.runtime.sendMessage({ type: "set-key", provider: el.provider.value, key });
  el.apiKey.value = "";
  config = await browser.runtime.sendMessage({ type: "config" });
  refreshKeyState();
  say("Key saved for this session.", "notice");
});

el.clearKey.addEventListener("click", async () => {
  await browser.runtime.sendMessage({ type: "clear-key", provider: el.provider.value });
  config = await browser.runtime.sendMessage({ type: "config" });
  refreshKeyState();
  say("Key forgotten.", "notice");
});

el.loadModels.addEventListener("click", async () => {
  const result = await browser.runtime.sendMessage({
    type: "models",
    provider: el.provider.value,
    baseUrl: el.baseUrl.value || undefined,
  });
  if (result.error) return say(result.error, "error");
  say(result.models.length ? result.models.slice(0, 40).join("\n") : "No models reported.", "notice");
});

el.cancel.addEventListener("click", () => {
  port?.postMessage({ type: "cancel" });
  current?.remove();
  current = null;
  el.cancel.hidden = true;
  el.send.disabled = false;
});

el.send.addEventListener("click", async () => {
  const prompt = el.prompt.value.trim();
  if (!prompt) return;

  if (el.baseUrl.value || el.model.value) {
    config = await browser.runtime.sendMessage({
      type: "set-config",
      patch: { baseUrl: el.baseUrl.value.trim(), model: el.model.value.trim() },
    });
  }

  say(prompt, "user");
  el.prompt.value = "";

  const answer = say("", "");
  current = answer;
  el.send.disabled = true;
  el.cancel.hidden = false;

  port = browser.runtime.connect({ name: "chat" });
  port.onMessage.addListener((msg) => {
    if (msg.type === "delta") {
      answer.textContent += msg.text;
      el.log.scrollTop = el.log.scrollHeight;
    } else if (msg.type === "notice") {
      say(msg.text, "notice");
    } else if (msg.type === "error") {
      answer.remove();
      say(msg.text, "error");
      finish();
    } else if (msg.type === "done") {
      finish();
    }
  });
  port.onDisconnect.addListener(finish);

  port.postMessage({
    type: "send",
    prompt,
    context: { page: el.ctxPage.checked, selection: el.ctxSelection.checked },
  });

  function finish() {
    current = null;
    el.send.disabled = false;
    el.cancel.hidden = true;
    port = null;
  }
});

el.prompt.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
    event.preventDefault();
    el.send.click();
  }
});

boot();
