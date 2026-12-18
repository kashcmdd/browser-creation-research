// Minimal streaming client. Two dialects, no SDK, no proxy, no telemetry.

function joinUrl(base, path) {
  return `${String(base).replace(/\/+$/, "")}${path}`;
}

function buildRequest({ preset, baseUrl, model, apiKey, messages }) {
  const base = baseUrl || preset.baseUrl;

  if (preset.dialect === "anthropic") {
    const system = messages
      .filter((m) => m.role === "system")
      .map((m) => m.content)
      .join("\n\n");
    const rest = messages.filter((m) => m.role !== "system");
    return {
      url: joinUrl(base, "/messages"),
      headers: {
        "content-type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
        "anthropic-dangerous-direct-browser-access": "true",
      },
      body: {
        model,
        max_tokens: 2048,
        stream: true,
        ...(system ? { system } : {}),
        messages: rest,
      },
    };
  }

  return {
    url: joinUrl(base, "/chat/completions"),
    headers: {
      "content-type": "application/json",
      ...(apiKey ? { authorization: `Bearer ${apiKey}` } : {}),
    },
    body: { model, stream: true, messages },
  };
}

// Turn a byte stream into SSE `data:` payloads.
// Normalised: CRLF and CR line endings, and a final event without a trailing
// blank line is still yielded.
export async function* sseEvents(response) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  function* flush(chunk) {
    for (const line of chunk.split("\n")) {
      if (!line.startsWith("data:")) continue;
      const data = line.slice(5).trim();
      if (data && data !== "[DONE]") yield data;
    }
  }

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    buffer = buffer.replace(/\r\n?/g, "\n");
    let split;
    while ((split = buffer.indexOf("\n\n")) !== -1) {
      const chunk = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      yield* flush(chunk);
    }
  }

  buffer += decoder.decode();
  buffer = buffer.replace(/\r\n?/g, "\n").trim();
  if (buffer) yield* flush(buffer);
}

function deltaFrom(preset, json) {
  if (preset.dialect === "anthropic") {
    if (json.type === "content_block_delta") return json.delta?.text || "";
    return "";
  }
  return json.choices?.[0]?.delta?.content || "";
}

export async function* streamChat({
  preset,
  baseUrl,
  model,
  apiKey,
  messages,
  signal,
}) {
  const { url, headers, body } = buildRequest({
    preset,
    baseUrl,
    model,
    apiKey,
    messages,
  });

  const response = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    signal,
  });

  if (!response.ok) {
    const detail = await response.text().catch(() => "");
    throw new Error(`${response.status} ${response.statusText}: ${detail.slice(0, 400)}`);
  }

  for await (const data of sseEvents(response)) {
    let json;
    try {
      json = JSON.parse(data);
    } catch {
      continue; // keep-alive or non-JSON comment
    }
    const delta = deltaFrom(preset, json);
    if (delta) yield delta;
  }
}

// Best-effort model discovery. Not all OpenAI-compatible servers implement it.
export async function listModels({ preset, baseUrl, apiKey, timeoutMs = 15000 }) {
  const base = baseUrl || preset.baseUrl;
  const signal = typeof AbortSignal !== "undefined" && AbortSignal.timeout ? AbortSignal.timeout(timeoutMs) : undefined;
  const response = await fetch(joinUrl(base, "/models"), {
    headers: apiKey ? { authorization: `Bearer ${apiKey}` } : {},
    signal,
  });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  const json = await response.json();
  const rows = Array.isArray(json.data) ? json.data : Array.isArray(json) ? json : [];
  return rows.map((r) => r.id || r.name).filter(Boolean);
}
