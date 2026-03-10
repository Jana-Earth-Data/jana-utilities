#!/usr/bin/env python3
"""
Markdown to PDF Converter (marketing documents)
-----------------------------------------------
Converts Markdown files to styled PDFs using pypandoc (MD→HTML) and fpdf2 (HTML→PDF).
Output goes to the marketing_pdfs folder by default.

IMPORTANT: Run with the project virtual environment so dependencies are available:
    source scripts/.venv/bin/activate
    pip install -r scripts/requirements.txt
    python scripts/md_to_pdf.py "Company Overviews/Jana_Company_Summary_Data_Scientists.md"

Usage:
    python md_to_pdf.py <path>              # Single file → marketing_pdfs/
    python md_to_pdf.py <path> -o <dir>     # Custom output directory
    python md_to_pdf.py --list              # Convert all branded docs
"""

import argparse
import os
import re
import sys
from pathlib import Path

try:
    import pypandoc
except ImportError:
    print("Error: pypandoc not installed. Activate venv and run: pip install -r scripts/requirements.txt")
    sys.exit(1)
try:
    from fpdf import FPDF
except ImportError:
    print("Error: fpdf2 not installed. Activate venv and run: pip install -r scripts/requirements.txt")
    sys.exit(1)

# Repo root (parent of scripts/)
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
DEFAULT_OUTPUT_DIR = ROOT / "marketing_pdfs"
LOGO_PATH = ROOT / "logos" / "green_logo.png"

EXCLUDE_DIRS = {"budget", "To Do", "reports", "scripts", "timeline", "website"}
EXCLUDE_FILES = {"document_inventory_20260209.md"}


def get_branded_md_files():
    """Same in-scope list as add_doc_branding: all .md except exclude dirs and inventory."""
    out = []
    for dirpath, _dirnames, filenames in os.walk(ROOT):
        dirname = dirpath.replace(str(ROOT), "").lstrip(os.sep).replace("\\", "/")
        if dirname and any(d in dirname.split("/") for d in EXCLUDE_DIRS):
            continue
        for name in filenames:
            if not name.endswith(".md") or name in EXCLUDE_FILES:
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    if "Jana Earth Data Nepal Pvt. Ltd © 2026" in f.read():
                        out.append(Path(path))
            except Exception:
                pass
    return sorted(out)


def _html_fix_image_paths(html: str, base_dir: Path) -> str:
    """Replace relative img src (e.g. ../logos/green_logo.png) with absolute path for logo."""
    logo_abs = str(LOGO_PATH.resolve())
    html = re.sub(
        r'src="([^"]*logos/green_logo\.png)"',
        f'src="{logo_abs}"',
        html,
        flags=re.I,
    )
    return html


def _html_fix_unicode_for_pdf(html: str) -> str:
    """Replace Unicode chars and emoji that Helvetica doesn't support."""
    replacements = {
        "\u2019": "'",
        "\u2018": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",  # ellipsis
        "\u2248": "~",   # approximate
        "\u2192": "->",  # right arrow
        "\u2190": "<-",
        "\u2082": "2",   # subscript 2
        "\u2083": "3",   # subscript 3
        "\u2084": "4",   # subscript 4
        "\u2194": "<->", # left-right arrow
        "\u2713": "[OK]",
        "\u2714": "[OK]",
        "\u23f1": "",
        "\u23f0": "",
        "\ufe0f": "",    # variation selector
        "\u2008": " ",   # punctuation space
        "\u2009": " ",   # thin space
        "\u200a": " ",   # hair space
        "\u202f": " ",   # narrow no-break space
        "\u2093": "x",   # subscript x
        "\u2260": "!=",  # not equal
        "\u03bc": "u",   # mu (micro)
        "\ufe0e": "",    # variation selector
    }
    for uchar, ascii_char in replacements.items():
        html = html.replace(uchar, ascii_char)
    # Remove emoji and symbol ranges
    emoji_removal = re.compile(
        "[\U0001f300-\U0001f9ff\u2600-\u26ff\u2700-\u27bf\U0001f1e0-\U0001f1ff\u23e9-\u23f3]"
    )
    html = emoji_removal.sub("", html)
    return html


def _html_strip_head(html: str) -> str:
    """Remove <head>...</head> and any <style>...</style> so fpdf2 doesn't render CSS as body text."""
    html = re.sub(r"<style[^>]*>.*?</style\s*>", "", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<head[^>]*>.*?</head\s*>", "", html, flags=re.DOTALL | re.IGNORECASE)
    return html


def _html_strip_pandoc_title_block(html: str) -> str:
    """Remove pandoc's <header id='title-block-header'> with filename as title so logo/email table is first."""
    html = re.sub(
        r'<header\s+id="title-block-header"[^>]*>.*?</header\s*>',
        "",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return html


def _html_strip_logo_table(html: str) -> str:
    """Remove the first table (logo + email header) so we can draw it with FPDF native API."""
    return re.sub(
        r"<table[^>]*width=\"100%\"[^>]*>.*?</table\s*>",
        "",
        html,
        count=1,
        flags=re.DOTALL | re.IGNORECASE,
    )


def _html_flatten_nested_in_tables(html: str) -> str:
    """Flatten nested tags inside table cells so fpdf2 can render."""
    for tag in ("strong", "b", "em", "i", "code", "span"):
        html = re.sub(f"<{tag}[^>]*>", "", html, flags=re.I)
        html = re.sub(f"</{tag}>", "", html, flags=re.I)
    # Collapse nested <td> and <tr>: repeated open/close so fpdf2 doesn't see nested table cells
    for _ in range(10):
        prev = html
        html = re.sub(r"(<td[^>]*>)\s*<td[^>]*>", r"\1 ", html, flags=re.I)
        html = re.sub(r"\s*</td>\s*</td>", "</td>", html, flags=re.I)
        if html == prev:
            break
    return html


def convert_file(md_path: Path, output_dir: Path) -> bool:
    """Convert one Markdown file to PDF via HTML."""
    md_path = md_path.resolve()
    if not md_path.exists() or md_path.suffix.lower() != ".md":
        print(f"✗ Skip (not .md or missing): {md_path}")
        return False
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{md_path.stem}.pdf"
    try:
        html_content = pypandoc.convert_file(
            str(md_path),
            "html",
            extra_args=["--standalone", "--metadata", "title="],  # no title block; we use logo/email header
        )
        html_content = _html_fix_image_paths(html_content, md_path.parent)
        html_content = _html_fix_unicode_for_pdf(html_content)
        # Strip <head> and <style> first so fpdf2 doesn't render CSS as body text
        html_content = _html_strip_head(html_content)
        # Remove pandoc's title block (filename as h1) so logo/email table is first
        html_content = _html_strip_pandoc_title_block(html_content)
        html_content = _html_flatten_nested_in_tables(html_content)
        # Strip logo/email table; we draw it with native FPDF so the logo actually appears
        html_content = _html_strip_logo_table(html_content)
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Helvetica", size=11)
        logo_abs = str(LOGO_PATH.resolve())
        logo_w_mm = 42
        logo_y_top = 4
        # Logo height in mm (assume square if we can't get dimensions)
        try:
            from PIL import Image
            with Image.open(LOGO_PATH) as im:
                w_px, h_px = im.size
                logo_h_mm = logo_w_mm * (h_px / w_px) if w_px else logo_w_mm
        except Exception:
            logo_h_mm = logo_w_mm
        # Draw logo at top; email on same line as bottom of logo (as in the md table)
        if LOGO_PATH.exists():
            pdf.image(logo_abs, x=10, y=logo_y_top, w=logo_w_mm)
        pdf.set_font("Helvetica", size=10)
        email_cell_h = 6
        email_y = logo_y_top + logo_h_mm - email_cell_h
        pdf.set_xy(0, email_y)
        pdf.cell(0, email_cell_h, "info@jana.earth", align="R")
        # Space below header so hr and title start under the logo (no overlap)
        pdf.set_y(logo_y_top + logo_h_mm + 4)
        pdf.write_html(html_content)
        pdf.output(str(pdf_path))
        print(f"✓ {md_path.name} → {pdf_path.name}")
        return True
    except Exception as e:
        print(f"✗ {md_path.name}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Convert Markdown (marketing) documents to PDF. Use scripts/.venv."
    )
    parser.add_argument("path", nargs="?", help="Single .md file to convert")
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUTPUT_DIR), help="Output directory (default: marketing_pdfs)")
    parser.add_argument("--list", action="store_true", help="Convert all branded docs into output dir")
    args = parser.parse_args()

    output_dir = Path(args.output).resolve()
    if args.list:
        files = get_branded_md_files()
        if not files:
            print("No branded .md files found.")
            sys.exit(0)
        print(f"Converting {len(files)} file(s) → {output_dir}\n")
        ok = sum(1 for f in files if convert_file(f, output_dir))
        print(f"\nDone: {ok}/{len(files)} succeeded")
        sys.exit(0 if ok == len(files) else 1)

    if not args.path:
        parser.print_help()
        sys.exit(1)
    input_path = Path(args.path).resolve()
    if not input_path.is_absolute():
        input_path = (ROOT / args.path).resolve()
    if not input_path.exists():
        print(f"Error: not found: {input_path}")
        sys.exit(1)
    success = convert_file(input_path, output_dir)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
