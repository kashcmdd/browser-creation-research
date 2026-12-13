// Generate runnable preview copies of the real pages.
//
// The extension pages call `browser.*`, which doesn't exist in a plain tab, so
// they render but never boot. These copies inject a mock API, letting us check
// layout and interaction in any Chromium (including headless) without Firefox
// and without a WebExtension runtime.
//
// Usage: node dev/preview.mjs
// Then serve `src/` and open /_preview-newtab.html or /_preview-sidebar.html?panel=1
//
// Generated files are gitignored. They are byte-copies of the real pages plus
// one <script> tag, so they cannot drift from the product markup.

import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "src");

const PAGES = ["newtab", "sidebar"];
const TAG = '<script src="../dev/preview-shim.js"></script>';

for (const page of PAGES) {
  const html = await readFile(join(src, `${page}.html`), "utf8");
  if (!html.includes("<head>")) throw new Error(`${page}.html has no <head>`);
  const out = html.replace("<head>", `<head>\n    ${TAG}`);
  await writeFile(join(src, `_preview-${page}.html`), out);
  console.log(`generated src/_preview-${page}.html`);
}
