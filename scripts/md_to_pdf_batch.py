#!/usr/bin/env python3
"""
Batch export in-scope markdown files to PDF using Playwright (Chromium).
Same in-scope list as add_doc_branding.py.
Usage: python md_to_pdf_batch.py [--run] [--out DIR]
  --run    actually generate PDFs (default is dry-run)
  --out    output directory under repo root (default: pdf_export)
"""

import argparse
import os
import re
import html as html_module
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
EXCLUDE_DIRS = {"budget", "To Do", "reports", "scripts", "timeline", "website"}
EXCLUDE_FILES = {"document_inventory_20260209.md"}
DEFAULT_OUT = "pdf_export"
TEMP_DIR = SCRIPTS_DIR / ".temp"

PRINT_CSS = """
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
"""


def get_in_scope_md_files():
    listing = []
    for dirpath, _dirnames, filenames in os.walk(ROOT):
        rel_dir = Path(dirpath).relative_to(ROOT) if dirpath != str(ROOT) else Path(".")
        parts = rel_dir.parts
        if parts and parts[0] in EXCLUDE_DIRS:
            continue
        for name in filenames:
            if not name.endswith(".md") or name in EXCLUDE_FILES:
                continue
            rel = (rel_dir / name).as_posix()
            listing.append(rel)
    return sorted(listing)


def md_to_html(md_content: str, md_path: str, logo_file_url: str) -> str:
    raw_html = markdown.markdown(md_content, extensions=["tables", "fenced_code"])
    html = re.sub(
        r'src="[^"]*logos/green_logo\.png"',
        f'src="{logo_file_url}"',
        raw_html,
        flags=re.IGNORECASE,
    )
    title = html_module.escape(Path(md_path).stem)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{title}</title>
  <style>{PRINT_CSS}</style>
</head>
<body>
{html}
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser(description="Batch MD to PDF via Playwright")
    ap.add_argument("--run", action="store_true", help="Generate PDFs (default: dry run)")
    ap.add_argument("--out", default=DEFAULT_OUT, help=f"Output dir under repo root (default: {DEFAULT_OUT})")
    args = ap.parse_args()

    files = get_in_scope_md_files()
    print(f"In-scope .md files: {len(files)}")
    if not args.run:
        for f in files[:5]:
            print("  ", f)
        if len(files) > 5:
            print("  ... and", len(files) - 5, "more")
        print("Run with --run to generate PDFs.")
        return

    out_dir = ROOT / args.out
    logo_path = ROOT / "logos" / "green_logo.png"
    logo_file_url = logo_path.as_uri()

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    ok = 0
    err = 0
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            # Use system Chrome if Playwright's Chromium isn't installed
            browser = p.chromium.launch(headless=True, channel="chrome")
        for rel in files:
            md_path = ROOT / rel
            out_path = out_dir / rel.replace(".md", ".pdf").replace(".MD", ".pdf")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                md_content = md_path.read_text(encoding="utf-8", errors="replace")
                html = md_to_html(md_content, rel, logo_file_url)
                temp_name = rel.replace("/", "_").replace("\\", "_").replace(".md", ".html").replace(".MD", ".html")
                temp_html = TEMP_DIR / temp_name
                temp_html.write_text(html, encoding="utf-8")

                page = browser.new_page()
                page.goto(temp_html.as_uri(), wait_until="networkidle", timeout=10000)
                page.pdf(
                    path=str(out_path),
                    format="A4",
                    margin={"top": "20mm", "right": "20mm", "bottom": "20mm", "left": "20mm"},
                    print_background=True,
                )
                page.close()
                print("OK:", out_path)
                ok += 1
            except Exception as e:
                print("FAIL:", rel, e)
                err += 1
        browser.close()

    print(f"\nDone. {ok} PDFs written to {args.out}/. {err} failed.")
    if err:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
