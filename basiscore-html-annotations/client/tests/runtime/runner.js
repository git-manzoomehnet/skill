#!/usr/bin/env node
/*
 * Runs built client test pages in headless Chrome and writes a JSON report.
 *
 *   node runner.js <build-dir> [--report out.json] [--only print,list] [--timeout 30000] [--headed]
 *
 * The build dir is produced by `python client/scripts/run_client.py test --profile <name>`.
 * It is served over http://127.0.0.1:<port>/ ; /vendor/* is served from this folder's
 * node_modules (local profile only). Any HTTP method gets the static file, so POST endpoints
 * (dbsource, call, schemauploader) can be mocked with plain files; "<path>" falls back to
 * "<path>.json" and "<path>/index.json".
 *
 * Browser: BC_TEST_BROWSER=/path/to/chrome, otherwise the installed Google Chrome or Edge.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const http = require("http");

const args = process.argv.slice(2);
const opts = { dir: null, report: null, only: null, timeout: 30000, headed: false };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--report") opts.report = args[++i];
  else if (a === "--only") opts.only = args[++i].split(",").map((s) => s.trim().toLowerCase());
  else if (a === "--timeout") opts.timeout = parseInt(args[++i], 10);
  else if (a === "--headed") opts.headed = true;
  else opts.dir = path.resolve(a);
}
if (!opts.dir || !fs.existsSync(path.join(opts.dir, "cases.json"))) {
  console.error("usage: node runner.js <build-dir>  (build it with run_client.py test)");
  process.exit(2);
}

const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
  ".css": "text/css; charset=utf-8", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png" };
const VENDOR = {
  "/vendor/basiscore.min.js": path.join(__dirname, "node_modules", "basiscore", "dist", "basiscore.min.js"),
  "/vendor/alasql.min.js": path.join(__dirname, "node_modules", "alasql", "dist", "alasql.min.js"),
};
const requestLog = [];

function resolveFile(urlPath) {
  if (VENDOR[urlPath]) return VENDOR[urlPath];
  const p = path.normalize(path.join(opts.dir, decodeURIComponent(urlPath)));
  if (!p.startsWith(opts.dir)) return null;
  for (const c of [p, p + ".json", path.join(p, "index.json"), path.join(p, "index.html")]) {
    if (fs.existsSync(c) && fs.statSync(c).isFile()) return c;
  }
  return null;
}

const server = http.createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  let body = "";
  req.on("data", (d) => (body += d));
  req.on("end", () => {
    if (u.pathname === "/favicon.ico") { res.writeHead(204); return res.end(); }
    if (u.pathname === "/__log") {
      res.writeHead(200, { "Content-Type": MIME[".json"] });
      return res.end(JSON.stringify(requestLog));
    }
    if (u.pathname.startsWith("/mock/")) requestLog.push({ method: req.method, path: u.pathname, search: u.search, body });
    const file = resolveFile(u.pathname);
    if (!file) { res.writeHead(404); return res.end("not found"); }
    res.writeHead(200, { "Content-Type": MIME[path.extname(file)] || "application/octet-stream", "Cache-Control": "no-store" });
    fs.createReadStream(file).pipe(res);
  });
});

async function launch() {
  const { chromium } = require("playwright-core");
  const base = { headless: !opts.headed };
  if (process.env.BC_TEST_BROWSER) return chromium.launch({ ...base, executablePath: process.env.BC_TEST_BROWSER });
  for (const channel of ["chrome", "msedge"]) {
    try { return await chromium.launch({ ...base, channel }); } catch (_) {}
  }
  for (const p of ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]) {
    if (fs.existsSync(p)) return chromium.launch({ ...base, executablePath: p });
  }
  throw new Error("No Chrome found; set BC_TEST_BROWSER");
}

(async () => {
  const cases = JSON.parse(fs.readFileSync(path.join(opts.dir, "cases.json"), "utf8"));
  const selected = cases.cases.filter((c) => !opts.only || opts.only.includes(c.name.toLowerCase()) || opts.only.includes(c.command));
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const port = server.address().port;
  const browser = await launch();
  const results = [];
  for (const c of selected) {
    const page = await browser.newPage();
    const consoleLines = [];
    page.on("console", (m) => consoleLines.push(m.type() + ": " + m.text()));
    let result;
    try {
      await page.goto(`http://127.0.0.1:${port}/${c.page}`, { waitUntil: "load", timeout: opts.timeout });
      await page.waitForFunction(() => window.__bcResult, null, { timeout: opts.timeout });
      result = await page.evaluate(() => window.__bcResult);
    } catch (e) {
      result = { ok: false, assertions: 0, failures: ["runner: " + e.message.split("\n")[0]], known: [], errors: [] };
    }
    result.console = consoleLines.slice(0, 50);
    results.push({ name: c.name, command: c.command, title: c.title, ...result });
    const mark = result.ok ? "PASS" : "FAIL";
    console.log(`${mark}  ${c.name.padEnd(16)} ${result.assertions} assertions${result.known.length ? `, ${result.known.length} known-defect checks` : ""}`);
    for (const f of result.failures) console.log("      x " + f);
    for (const e of result.errors) console.log("      ! " + e);
    for (const k of result.known) console.log(`      ~ known defect ${k.holds ? "FIXED in this runtime" : "still present"}: ${k.message}`);
    await page.close();
  }
  await browser.close();
  server.close();
  const passed = results.filter((r) => r.ok).length;
  const summary = { profile: cases.profile, libraries: cases.libraries, browser: browser.version ? undefined : undefined,
    date: new Date().toISOString(), total: results.length, passed, failed: results.length - passed, results };
  if (opts.report) fs.writeFileSync(opts.report, JSON.stringify(summary, null, 2) + "\n");
  console.log(`\n${passed}/${results.length} command cases passed (profile: ${cases.profile})`);
  process.exit(passed === results.length ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
