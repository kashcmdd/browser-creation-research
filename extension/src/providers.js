// Provider presets. Adding a provider is a row here, not a code change (A9).
//
// dialect: "openai"    -> POST {base}/chat/completions, SSE deltas at
//                         choices[0].delta.content
//          "anthropic" -> POST {base}/messages, SSE at content_block_delta
//
// Anything OpenAI-compatible works by pasting a base URL, including providers
// that don't have a preset. "needsBaseUrl" marks presets we deliberately don't
// guess a URL for.

export const PRESETS = {
  openai: {
    label: "OpenAI",
    dialect: "openai",
    baseUrl: "https://api.openai.com/v1",
    defaultModel: "gpt-4.1-mini",
    needsKey: true,
  },
  deepseek: {
    label: "DeepSeek",
    dialect: "openai",
    baseUrl: "https://api.deepseek.com/v1",
    defaultModel: "deepseek-chat",
    needsKey: true,
  },
  opencodego: {
    label: "OpenCode Go",
    dialect: "openai",
    baseUrl: "",
    defaultModel: "",
    needsKey: true,
    needsBaseUrl: true,
    note: "Paste the base URL from your OpenCode Go account page. Assumed OpenAI-compatible; if not, it needs a dialect.",
  },
  openrouter: {
    label: "OpenRouter",
    dialect: "openai",
    baseUrl: "https://openrouter.ai/api/v1",
    defaultModel: "",
    needsKey: true,
  },
  ollama: {
    label: "Ollama (local)",
    dialect: "openai",
    baseUrl: "http://localhost:11434/v1",
    defaultModel: "llama3.1",
    needsKey: false,
  },
  lmstudio: {
    label: "LM Studio (local)",
    dialect: "openai",
    baseUrl: "http://localhost:1234/v1",
    defaultModel: "",
    needsKey: false,
  },
  llamacpp: {
    label: "llama.cpp (local)",
    dialect: "openai",
    baseUrl: "http://localhost:8080/v1",
    defaultModel: "",
    needsKey: false,
  },
  anthropic: {
    label: "Anthropic",
    dialect: "anthropic",
    baseUrl: "https://api.anthropic.com/v1",
    defaultModel: "claude-sonnet-4-5",
    needsKey: true,
  },
  custom: {
    label: "Custom endpoint",
    dialect: "openai",
    baseUrl: "",
    defaultModel: "",
    needsKey: true,
    needsBaseUrl: true,
  },
};

export function resolvePreset(id) {
  return PRESETS[id] || PRESETS.custom;
}

// A provider is usable only when it has a base URL and (if required) a key.
export function isConfigured(id, key, customBaseUrl = "") {
  const p = resolvePreset(id);
  const hasUrl = Boolean(p.baseUrl || customBaseUrl);
  const hasKey = !p.needsKey || Boolean(key);
  return hasUrl && hasKey;
}
