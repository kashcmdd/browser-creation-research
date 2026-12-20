# Assistant extension — E8 skeleton

A plain WebExtension that provides the AI surface described in
[docs/06-ai-surface.md](../docs/06-ai-surface.md). In the forked Windows build
it ships as a **built-in add-on** (`e6/install_builtin_addon.py` stages it in
`builtin-addons/assistant/` and lists it in `built_in_addons.json`); the same
directory still loads in stock Firefox for development.

## Load it

1. `about:debugging#/runtime/this-firefox` → **Load Temporary Add-on**
2. Pick `extension/manifest.json`

Requires Firefox 128+ (module background scripts, `storage.session`).

The new tab page becomes the minimal ask/search surface, and **Assistant**
appears in the sidebar. Nothing leaves the machine until you configure a
provider *and* send a message.

## Configure a provider

Settings (⚙) → pick a preset:

| Preset | Base URL | Key |
|---|---|---|
| OpenAI | filled in | required |
| DeepSeek | filled in | required |
| OpenCode Go | **you supply** | required |
| OpenRouter | filled in | required |
| Ollama / LM Studio / llama.cpp | `localhost` | not needed |
| Anthropic | filled in | required |
| Custom | you supply | optional |

Anything OpenAI-compatible works by pasting a base URL — adding a provider is a
row in `src/providers.js`, not a code change (A9).

## What's real, what's stubbed

**Real**

- **Bundled blocker**: `webRequest` cancellation against `src/blocklist.json`,
  shipped with the extension so blocking never depends on a remote list
  service. Subresources only; navigation is untouched.
- Streaming chat over SSE for both dialects (`openai`, `anthropic`)
- Provider presets including fully local endpoints
- Session-only key storage (`storage.session`), never `prefs` or `storage.local`
- Page/selection context extraction on demand, with redaction of card-like and
  token-like strings
- Untrusted-content framing for page text (prompt-injection defence, first pass)
- Minimal new tab: search + ask, local recents only, zero remote suggestions

**Stubbed / missing**

- **OS keyring** (A2). Keys live in `storage.session` until a native-messaging
  host exists. This is the known gap; `src/keys.js` is the only file that
  changes when it lands.
- **Egress log** (A7). Not implemented.
- **Actions** (A6). No clicking or typing. Read-only by design.
- **Model list** for providers that don't implement `/v1/models`.
- **No settings UI for the system prompt** — hardcoded untrusted-content
  framing only.

## Blocker test (A/B)

The shipped list no longer contains a test fixture. To test, copy the extension
to a temp dir, add `"127.0.0.2"` to `src/blocklist.js` in the copy (or set
`storage.local.customBlocklist = ["127.0.0.2"]`), install it with
`Addons(m).install(path, temp=True)`, and load a page requesting a control
image on `127.0.0.1` and a tracked image on `127.0.0.2`:

| | control (`127.0.0.1`) | listed host (`127.0.0.2`) |
|---|---|---|
| extension off | loaded | **loaded** |
| extension on | loaded | **error** |

That is the bundled-list claim, proven without Mozilla's list service.

## What changed after review (2026-12-18)

- Page context is sent as a **user** message inside explicit delimiters — never
  as `system`.
- Redaction covers URL query strings, emails, ids, `key=value` secrets, JWTs,
  AWS keys, bearer tokens and private keys, and applies to title/URL/selection.
- Exact payload preview with Send/Cancel before page text leaves the machine.
- Local egress log (`storage.local.egressLog`, last 50 sends).
- Page context is refused in private windows.
- Chat keeps conversation history; requests time out after 60 s.
- Blocker: synchronous listener, label-walk lookup, first-party skip, debounced
  badge/storage, user additions via `storage.local.customBlocklist`.
- Unit checks: `node dev/test.mjs` (redaction + SSE LF/CRLF/no-trailing + markdown link-host display).
- Manifest permissions narrowed: `tabs` and `activeTab` removed; `<all_urls>`
  host permission already covers page extraction and the blocker.
- Markdown links append the real destination host when the label doesn't show
  it, so `[apple.com](https://evil.example)` cannot disguise the origin.
- Built-in Assistant gets `privateBrowsingAllowed` as a privileged app add-on;
  the audit asserts it, so the blocker webRequest listener also runs in
  private windows while page context extraction still refuses private tabs.

## Security notes

- `host_permissions: <all_urls>` is required because the provider base URL is
  user-supplied. It is the widest permission in the manifest and the one to
  narrow once presets are fixed.
- Page text is treated as data, never instructions. That reduces but does not
  eliminate prompt-injection risk — which is why actions ship last.
- Keys are readable by anything running in the extension's context. That is
  acceptable for a spike and unacceptable for a release; hence A2.

## Preview and screenshot (no Firefox needed)

```bash
cd extension
npm install                 # puppeteer, dev only
node dev/preview.mjs        # generate src/_preview-*.html with a mocked browser.*
python3 -m http.server 8899 --bind 127.0.0.1 &
node dev/screenshot.mjs /tmp/shots
```

Serve the **extension root** (the shim lives in `dev/`). This renders the real
markup, CSS and JS with a mock WebExtension API, which is how the `hidden`
attribute bug (`display: grid` beating `[hidden]`) was found. It is not a
substitute for loading the extension in Firefox — it can't test permissions,
the real `browser.*` behaviour, or provider calls.

## Test the plumbing without a model

```bash
# OpenAI-compatible local server on :11434
ollama serve
```

Then set provider **Ollama**, model `llama3.1`, and send a message. If it
streams, the adapter works and every hosted preset is the same code path.
