// Dev-only mock of the WebExtension API, for previewing the UI in a plain tab.
// Deleted after the preview run. Never shipped.
(function () {
  const store = { local: {}, session: {} };
  const area = (name) => ({
    async get(key) {
      if (!key) return { ...store[name] };
      if (typeof key === "string") return { [key]: store[name][key] };
      return {};
    },
    async set(obj) {
      Object.assign(store[name], obj);
    },
    async remove(key) {
      delete store[name][key];
    },
  });

  const PRESETS = {
    openai: { label: "OpenAI", baseUrl: "https://api.openai.com/v1", defaultModel: "gpt-4.1-mini", needsKey: true },
    deepseek: { label: "DeepSeek", baseUrl: "https://api.deepseek.com/v1", defaultModel: "deepseek-chat", needsKey: true },
    opencodego: { label: "OpenCode Go", baseUrl: "", defaultModel: "", needsKey: true, needsBaseUrl: true, note: "Paste the base URL from your OpenCode Go account page." },
    openrouter: { label: "OpenRouter", baseUrl: "https://openrouter.ai/api/v1", defaultModel: "", needsKey: true },
    ollama: { label: "Ollama (local)", baseUrl: "http://localhost:11434/v1", defaultModel: "llama3.1", needsKey: false },
    lmstudio: { label: "LM Studio (local)", baseUrl: "http://localhost:1234/v1", defaultModel: "", needsKey: false },
    llamacpp: { label: "llama.cpp (local)", baseUrl: "http://localhost:8080/v1", defaultModel: "", needsKey: false },
    anthropic: { label: "Anthropic", baseUrl: "https://api.anthropic.com/v1", defaultModel: "claude-sonnet-4-5", needsKey: true },
    custom: { label: "Custom endpoint", baseUrl: "", defaultModel: "", needsKey: true, needsBaseUrl: true },
  };

  let config = { provider: "ollama", baseUrl: "", model: "llama3.1", hasKey: false };

  store.local.recents = ["how does servo embed a compositor", "vertical tabs firefox"];

  window.browser = {
    storage: { local: area("local"), session: area("session") },
    tabs: { async query() { return [{ id: 1 }]; } },
    scripting: { async executeScript() { return [{ result: { title: "", url: "", selection: "", text: "" } }]; } },
    runtime: {
      onMessage: { addListener() {} },
      onConnect: { addListener() {} },
      async sendMessage(msg) {
        if (msg.type === "presets") return PRESETS;
        if (msg.type === "config") return config;
        if (msg.type === "set-config") { config = { ...config, ...msg.patch, hasKey: false }; return config; }
        if (msg.type === "set-key") { config.hasKey = true; return { ok: true }; }
        if (msg.type === "clear-key") { config.hasKey = false; return { ok: true }; }
        if (msg.type === "models") return { models: ["llama3.1", "qwen3", "mistral"] };
        return {};
      },
      connect() {
        const listeners = [];
        return {
          postMessage(msg) {
            if (msg.type !== "send") return;
            const chunks = ["This ", "is ", "a ", "preview ", "response ", "rendered ", "by ", "the ", "mock."];
            chunks.forEach((text, i) =>
              setTimeout(() => listeners.forEach((fn) => fn({ type: "delta", text })), 120 * (i + 1))
            );
          },
          onMessage: { addListener(fn) { listeners.push(fn); } },
          onDisconnect: { addListener() {} },
        };
      },
    },
  };

  // Make the sidebar panel look like a panel rather than a full-width page.
  if (new URLSearchParams(location.search).has("panel")) {
    document.addEventListener("DOMContentLoaded", () => {
      document.body.style.maxWidth = "420px";
      document.body.style.height = "720px";
      document.body.style.margin = "0 auto";
      document.body.style.borderInline = "1px solid var(--line)";
    });
  }
})();
