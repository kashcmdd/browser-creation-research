// Tiny, safe markdown renderer: builds DOM nodes, never uses innerHTML.
// Covers what chat answers actually use: fenced code, inline code, bold,
// http(s) links, and line breaks.

function inline(parent, text, doc) {
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\(https?:\/\/[^\s)]+\))/g;
  let last = 0;
  let m;
  while ((m = re.exec(text))) {
    if (m.index > last) parent.append(doc.createTextNode(text.slice(last, m.index)));
    const tok = m[0];
    if (tok.startsWith("`")) {
      const code = doc.createElement("code");
      code.textContent = tok.slice(1, -1);
      parent.append(code);
    } else if (tok.startsWith("**")) {
      const b = doc.createElement("strong");
      b.textContent = tok.slice(2, -2);
      parent.append(b);
    } else {
      const mm = /^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/.exec(tok);
      const a = doc.createElement("a");
      a.textContent = mm[1];
      a.href = mm[2];
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      parent.append(a);
      // Always expose the real destination host next to the label so link
      // text like "[apple.com](https://evil.example)" cannot disguise it.
      let host = "";
      try {
        host = new URL(mm[2]).host.toLowerCase();
      } catch {}
      if (host && !mm[1].toLowerCase().includes(host)) {
        const span = doc.createElement("span");
        span.className = "md-link-host";
        span.textContent = ` (${host})`;
        parent.append(span);
      }
    }
    last = m.index + tok.length;
  }
  if (last < text.length) parent.append(doc.createTextNode(text.slice(last)));
}

export function renderMarkdown(container, text, doc = document) {
  container.replaceChildren();
  const lines = String(text || "").split("\n");
  let i = 0;
  while (i < lines.length) {
    if (lines[i].startsWith("```")) {
      const lang = lines[i].slice(3).trim();
      const buf = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith("```")) buf.push(lines[i++]);
      i += 1; // closing fence
      const pre = doc.createElement("pre");
      const code = doc.createElement("code");
      if (lang) code.dataset.lang = lang;
      code.textContent = buf.join("\n");
      pre.append(code);
      container.append(pre);
      continue;
    }
    const p = doc.createElement("div");
    inline(p, lines[i], doc);
    container.append(p);
    i += 1;
  }
}
