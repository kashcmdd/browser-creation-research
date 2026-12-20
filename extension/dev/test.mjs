// Unit checks for pure helpers. Node only, no browser, no network.
//   node dev/test.mjs
import assert from "node:assert/strict";
import { redactText, stripUrl } from "../src/redact.js";
import { sseEvents } from "../src/ai.js";
import { renderMarkdown } from "../src/markdown.js";

// --- redaction -------------------------------------------------------------
const cases = [
  ["card", "4111 1111 1111 1111", "[redacted-card]"],
  ["email", "user@example.com", "[redacted-email]"],
  ["sin", "123-456-789", "[redacted-id]"],
  ["password", "password: hunter2", "password: [redacted]"],
  ["token param", "token=abc123def", "token=[redacted]"],
  ["aws", "AKIAIOSFODNN7EXAMPLE", "[redacted-aws-key]"],
  ["bearer", "Bearer abcdefghijklmnop123456", "Bearer [redacted]"],
  ["url query", "https://x.test/reset?token=abc&user=bob", "https://x.test/reset"],
];
for (const [name, input, expected] of cases) {
  const out = redactText(input).text;
  assert.ok(out.includes(expected), `${name}: ${out}`);
  assert.ok(!out.includes("hunter2") && !out.includes("abc123"), `${name} leaked: ${out}`);
}
assert.equal(stripUrl("https://u:p@a.test/p?token=1#frag"), "https://a.test/p");
console.log("redaction ok");

// --- SSE: LF, CRLF, and final event without trailing blank line ------------
async function collect(text) {
  const bytes = new TextEncoder().encode(text);
  const stream = new ReadableStream({
    start(c) { c.enqueue(bytes); c.close(); },
  });
  const out = [];
  for await (const d of sseEvents({ body: stream })) out.push(d);
  return out;
}
const delta = (t) => `data: ${JSON.stringify({ choices: [{ delta: { content: t } }] })}\n`;
const lf = await collect(delta("Hello") + "\n" + delta("World") + "\n");
assert.equal(lf.length, 2, "LF events");
const crlf = await collect((delta("Hello") + "\r\n" + delta("World") + "\r\n").replaceAll("\n", "\r\n").replaceAll("\r\r", "\r"));
assert.ok(crlf.length >= 1, "CRLF produced nothing");
const noTrail = await collect(delta("End"));
assert.equal(noTrail.length, 1, "final event without trailing blank line dropped");
console.log("sse ok");

// --- markdown: link destination host is always shown next to its label -----
function fakeDoc() {
  const node = (tag) => ({
    tag,
    children: [],
    textContent: "",
    className: "",
    href: "",
    target: "",
    rel: "",
    append(...kids) {
      this.children.push(...kids);
    },
    replaceChildren() {
      this.children = [];
    },
  });
  return {
    createElement: node,
    createTextNode: (text) => ({ tag: "#text", textContent: text, children: [] }),
  };
}
const doc = fakeDoc();
const box = doc.createElement("div");
renderMarkdown(box, '[apple.com](https://evil.example/login) and [ok.example](https://ok.example/x)', doc);
const para = box.children[0];
const a1 = para.children[0];
assert.equal(a1.tag, "a");
assert.equal(a1.textContent, "apple.com");
assert.equal(a1.href, "https://evil.example/login");
assert.equal(para.children[1].className, "md-link-host");
assert.equal(para.children[1].textContent, " (evil.example)");
const a2 = para.children.find((n) => n.tag === "a" && n.href.includes("ok.example"));
assert.ok(a2, "second link rendered");
assert.ok(!para.children.some((n) => n.className === "md-link-host" && n.textContent.includes("ok.example")),
  "matching label/host should not repeat the host");
console.log("markdown ok");
