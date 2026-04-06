#!/usr/bin/env node
/**
 * Batch export in-scope markdown files to PDF using Puppeteer (Chrome).
 * PDFs are written to the same folder as each source .md file.
 * After conversion, each .md file is moved to an "md files" subfolder of its source folder.
 * Same in-scope list as add_doc_branding.py (excludes budget, To Do, reports, scripts, timeline, website, md files).
 * Usage: node md_to_pdf_batch.js [--run] [--root PATH] [--only DIR]
 *   --run    actually run (default is dry-run and list files)
 *   --root   root directory to process (default: parent of scripts)
 *   --only   only process this subdirectory (e.g. hr)
 */

const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { marked } = require("marked");
const puppeteer = require("puppeteer");

const SCRIPTS_DIR = __dirname;
const DEFAULT_ROOT = path.resolve(SCRIPTS_DIR, "..");

const EXCLUDE_DIRS = new Set(["budget", "To Do", "reports", "scripts", "timeline", "website", "md files"]);
const EXCLUDE_FILES = new Set(["document_inventory_20260209.md", "README.md"]);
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

function getInScopeMdFiles(root, onlyDir) {
  const list = [];
  const walkRoot = onlyDir ? path.join(root, onlyDir) : root;
  if (onlyDir && !fs.existsSync(walkRoot)) {
    console.error("Directory not found:", onlyDir);
    return list;
  }
  function walk(dir) {
    let entries;
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true });
    } catch (e) {
      return;
    }
    for (const e of entries) {
      const full = path.join(dir, e.name);
      const rel = path.relative(root, full);
      const parts = rel.split(path.sep);
      if (e.isDirectory()) {
        if (!EXCLUDE_DIRS.has(e.name)) walk(full);
        continue;
      }
      if (!e.name.endsWith(".md") || EXCLUDE_FILES.has(e.name)) continue;
      list.push(rel.split(path.sep).join("/"));
    }
  }
  walk(walkRoot);
  return list.sort();
}

function escapeHtml(html) {
  return html
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function mdToHtml(mdContent, mdPath, root) {
  marked.setOptions({ gfm: true, breaks: false });
  const rawHtml = await marked.parse(mdContent);
  const logoAbs = pathToFileURL(path.join(root, "logos", "green_logo.png")).href;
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
  const rootIdx = args.indexOf("--root");
  const ROOT = rootIdx >= 0 && args[rootIdx + 1]
    ? path.resolve(args[rootIdx + 1])
    : DEFAULT_ROOT;
  const onlyIdx = args.indexOf("--only");
  const onlyDir = onlyIdx >= 0 && args[onlyIdx + 1] ? args[onlyIdx + 1] : null;

  const files = getInScopeMdFiles(ROOT, onlyDir);
  console.log(`In-scope .md files: ${files.length}`);
  if (!doRun) {
    console.log("Dry run. Pass --run to generate PDFs (output: same folder as source; .md moved to md files/)");
    files.slice(0, 5).forEach((f) => console.log("  ", f));
    if (files.length > 5) console.log("  ... and", files.length - 5, "more");
    return;
  }

  ensureDir(TEMP_DIR);

  const browser = await puppeteer.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox"],
  });

  let ok = 0;
  let err = 0;
  for (const rel of files) {
    const mdPath = path.join(ROOT, rel);
    const sourceDir = path.dirname(mdPath);
    const outPath = path.join(sourceDir, path.basename(rel, ".md") + ".pdf");
    const mdFilesDir = path.join(sourceDir, "md files");

    const tempHtml = path.join(TEMP_DIR, rel.replace(/\//g, "_").replace(/\.md$/i, ".html"));
    try {
      const md = fs.readFileSync(mdPath, "utf8");
      const html = await mdToHtml(md, rel, ROOT);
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

      ensureDir(mdFilesDir);
      fs.renameSync(mdPath, path.join(mdFilesDir, path.basename(mdPath)));
      console.log("OK:", outPath, "(moved .md to md files/)");
      ok++;
    } catch (e) {
      console.error("FAIL:", rel, e.message);
      err++;
    } finally {
      if (fs.existsSync(tempHtml)) fs.unlinkSync(tempHtml);
    }
  }

  await browser.close();
  console.log(`\nDone. ${ok} PDFs written to source folders; .md files moved to md files/ subfolders. ${err} failed.`);
  if (err) process.exit(1);
}

main();
