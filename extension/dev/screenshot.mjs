// Screenshot the preview pages with headless Chromium.
//
//   npm i puppeteer        # once, from extension/
//   node dev/preview.mjs
//   (cd extension && python3 -m http.server 8899 --bind 127.0.0.1) &
//   node dev/screenshot.mjs /tmp/shots
//
// Serve the *extension root*, not src/: the preview pages load the shim from
// ../dev/, which is outside src/.

import puppeteer from "puppeteer";
import { mkdir } from "node:fs/promises";

const outDir = process.argv[2] || "/tmp/opencode/shot";
await mkdir(outDir, { recursive: true });

const base = "http://127.0.0.1:8899/src/_preview-";
const browser = await puppeteer.launch({ args: ["--no-sandbox"], headless: true });
const problems = {};

async function shot(name, url, width, height, { dark = false, act } = {}) {
  const page = await browser.newPage();
  await page.setViewport({ width, height, deviceScaleFactor: 2 });
  if (dark) await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "dark" }]);

  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));

  await page.goto(url, { waitUntil: "networkidle0" });
  if (act) await act(page);
  await new Promise((r) => setTimeout(r, 500));
  await page.screenshot({ path: `${outDir}/${name}.png`, fullPage: false });
  await page.close();
  problems[name] = errors;
}

await shot("newtab", `${base}newtab.html`, 1180, 700);
await shot("newtab-dark", `${base}newtab.html`, 1180, 700, { dark: true });
await shot("sidebar", `${base}sidebar.html?panel=1`, 430, 760);
await shot("sidebar-settings", `${base}sidebar.html?panel=1`, 430, 760, {
  act: (page) => page.click("#toggle-settings"),
});
await shot("sidebar-chat", `${base}sidebar.html?panel=1`, 430, 760, {
  act: async (page) => {
    await page.type("#prompt", "Summarise this page in two lines");
    await page.click("#send");
    await new Promise((r) => setTimeout(r, 1400));
  },
});

await browser.close();
console.log(JSON.stringify(problems, null, 2));
