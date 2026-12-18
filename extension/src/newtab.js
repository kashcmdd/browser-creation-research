import { renderMarkdown } from "./markdown.js";

const $ = (id) => document.getElementById(id);

const el = { form: $("form"), q: $("q"), answer: $("answer"), recents: $("recents") };
const SEARCH = "https://duckduckgo.com/?q=";
const RECENTS_KEY = "recents";

let mode = "search";
let asking = false;

function setMode(next) {
  mode = next;
  for (const button of document.querySelectorAll("[data-mode]")) {
    button.setAttribute("aria-pressed", String(button.dataset.mode === next));
  }
  el.q.placeholder =
    next === "ask" ? "Ask a question…" : "Search the web, or ask a question…";
}

for (const button of document.querySelectorAll("[data-mode]")) {
  button.addEventListener("click", () => setMode(button.dataset.mode));
}

async function getRecents() {
  const stored = await browser.storage.local.get(RECENTS_KEY);
  return Array.isArray(stored[RECENTS_KEY]) ? stored[RECENTS_KEY] : [];
}

async function pushRecent(text) {
  const recents = await getRecents();
  const next = [text, ...recents.filter((r) => r !== text)].slice(0, 6);
  await browser.storage.local.set({ [RECENTS_KEY]: next });
  render(next);
}

function render(recents) {
  el.recents.replaceChildren();
  for (const text of recents) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.addEventListener("click", () => {
      el.q.value = text;
      el.form.requestSubmit();
    });
    el.recents.append(button);
  }
}

el.form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = el.q.value.trim();
  if (!query) return;

  await pushRecent(query);

  if (mode === "search") {
    location.href = SEARCH + encodeURIComponent(query);
    return;
  }

  const config = await browser.runtime.sendMessage({ type: "config" });
  if (!config.provider) {
    el.answer.textContent =
      "No provider configured. Open the Assistant sidebar and pick one.";
    return;
  }

  if (asking) return;
  asking = true;
  el.answer.textContent = "";
  el.answer.textContent = "Thinking…";

  const port = browser.runtime.connect({ name: "chat" });
  let answerText = "";
  const finish = () => {
    asking = false;
    port.disconnect();
  };
  port.onMessage.addListener((msg) => {
    if (msg.type === "delta") {
      answerText += msg.text;
      renderMarkdown(el.answer, answerText);
    } else if (msg.type === "error") {
      el.answer.textContent = msg.text;
      finish();
    } else if (msg.type === "done") {
      finish();
    }
  });
  port.onDisconnect.addListener(() => {
    asking = false;
  });
  port.postMessage({
    type: "send",
    prompt: query,
    history: [],
    context: { page: false, selection: false },
  });
});

getRecents().then(render);
