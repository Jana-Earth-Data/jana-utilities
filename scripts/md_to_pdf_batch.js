#!/usr/bin/env node
/**
 * Batch export in-scope markdown files to PDF using Puppeteer (Chrome).
 * Same in-scope list as add_doc_branding.py (excludes budget, To Do, reports, scripts, timeline, website).
 * Usage: node md_to_pdf_batch.js [--run] [--out DIR]
 *   --run    actually run (default is dry-run and list files)
 *   --out    output directory under repo root (default: pdf_export)
 */

const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { marked } = require("marked");
const puppeteer = require("puppeteer");

const SCRIPTS_DIR = __dirname;
const ROOT = path.resolve(SCRIPTS_DIR, "..");

const EXCLUDE_DIRS = new Set(["budget", "To Do", "reports", "scripts", "timeline", "website"]);
const EXCLUDE_FILES = new Set(["document_inventory_20260209.md"]);
const DEFAULT_OUT = "pdf_export";
const TEMP_DIR = path.join(SCRIPTS_DIR, ".temp");

// Print-friendly CSS (matches scripts/pdf_style.css intent)
const PRINT_CSS = `
@page { size: A4; margin: 2cm; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.5; color: #222; max-width: 100%; padding: 0 1em; }
h1 { font-size: 1.6em; margin-top: 0.8em; margin-bottom: 0.4em; color: #1a3d2e; }
h2 { font-size: 1.3em; margin-top: 0.8em; margin-bottom: 0.3em; color: #2d5a45; }
h3 { font-size: 1.1em; margin-top: 0.6em; margin-bottom: 0.25em; }
table { border-collapse: collapse; margin-bottom: 1em; }
td { padding: 0.25em 0.5em; vertical-align: middle; }
p { margin: 0.5em 0; }
strong { font-weight: 600; }
hr { border: none; border-top: 1px solid #ddd; margin: 1em 0; }
small { font-size: 0.85em; color: #555; }
`;

function getInScopeMdFiles() {
  const list = [];
  function walk(dir) {
    let entries;
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true });
    } catch (e) {
      return;
    }
    for (const e of entries) {
      const full = path.join(dir, e.name);
      const rel = path.relative(ROOT, full);
      const parts = rel.split(path.sep);
      if (e.isDirectory()) {
        if (!EXCLUDE_DIRS.has(e.name)) walk(full);
        continue;
      }
      if (!e.name.endsWith(".md") || EXCLUDE_FILES.has(e.name)) continue;
      list.push(rel.split(path.sep).join("/"));
    }
  }
  walk(ROOT);
  return list.sort();
}

function escapeHtml(html) {
  return html
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function mdToHtml(mdContent, mdPath) {
  marked.setOptions({ gfm: true, breaks: false });
  const rawHtml = await marked.parse(mdContent);
  const logoAbs = pathToFileURL(path.join(ROOT, "logos", "green_logo.png")).href;
  const html = rawHtml.replace(
    /src="[^"]*logos\/green_logo\.png"/gi,
    `src="${logoAbs}"`
  );
  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>${escapeHtml(path.basename(mdPath, ".md"))}</title>
  <style>${PRINT_CSS}</style>
</head>
<body>
${html}
</body>
</html>`;
}

function ensureDir(dir) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
}

async function main() {
  const args = process.argv.slice(2);
  const doRun = args.includes("--run");
  const outIdx = args.indexOf("--out");
  const outDirName = outIdx >= 0 && args[outIdx + 1] ? args[outIdx + 1] : DEFAULT_OUT;
  const outDir = path.join(ROOT, outDirName);

  const files = getInScopeMdFiles();
  console.log(`In-scope .md files: ${files.length}`);
  if (!doRun) {
    console.log("Dry run. Pass --run to generate PDFs.");
    files.slice(0, 5).forEach((f) => console.log("  ", f));
    if (files.length > 5) console.log("  ... and", files.length - 5, "more");
    return;
  }

  ensureDir(TEMP_DIR);
  ensureDir(outDir);

  const browser = await puppeteer.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox"],
  });

  let ok = 0;
  let err = 0;
  for (const rel of files) {
    const mdPath = path.join(ROOT, rel);
    const outPath = path.join(outDir, rel.replace(/\.md$/i, ".pdf"));
    ensureDir(path.dirname(outPath));

    try {
      const md = fs.readFileSync(mdPath, "utf8");
      const html = await mdToHtml(md, rel);
      const tempHtml = path.join(TEMP_DIR, rel.replace(/\//g, "_").replace(/\.md$/i, ".html"));
      fs.writeFileSync(tempHtml, html, "utf8");

      const page = await browser.newPage();
      await page.goto(pathToFileURL(tempHtml).href, {
        waitUntil: "networkidle0",
        timeout: 10000,
      });
      await page.pdf({
        path: outPath,
        format: "A4",
        margin: { top: "20mm", right: "20mm", bottom: "20mm", left: "20mm" },
        printBackground: true,
      });
      await page.close();
      console.log("OK:", outPath);
      ok++;
    } catch (e) {
      console.error("FAIL:", rel, e.message);
      err++;
    }
  }

  await browser.close();
  console.log(`\nDone. ${ok} PDFs written to ${outDirName}/. ${err} failed.`);
  if (err) process.exit(1);
}

main();
