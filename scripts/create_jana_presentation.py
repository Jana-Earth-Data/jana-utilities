#!/usr/bin/env python3
"""
Generate a Jana Earth Data PowerPoint presentation (.pptx).
Requires: pip install python-pptx
Usage:
  Default deck:  python create_jana_presentation.py [--output path/to/file.pptx]
  From markdown: python create_jana_presentation.py --input path/to/doc.md [-o path/to/out.pptx]
"""

import argparse
import re
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN


REPO_ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = REPO_ROOT / "logos" / "green_logo.png"


def _add_logo(slide, prs, logo_path=LOGO_PATH, width=Inches(1.0)):
    """Add the Jana green logo to the top-right corner of a slide."""
    if not logo_path.exists():
        return
    left = prs.slide_width - width - Inches(0.4)
    top = Inches(0.25)
    slide.shapes.add_picture(str(logo_path), left, top, width=width)


def _strip_md(s):
    """Remove markdown bold and extra whitespace."""
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    return " ".join(s.split()).strip()


def parse_md_to_slides(md_path):
    """
    Parse a markdown file into (title, subtitle_or_none, content_slides).
    content_slides = [(slide_title, [bullet, ...]), ...]
    """
    text = Path(md_path).read_text(encoding="utf-8")
    # Normalize and split on ## (section headers)
    parts = re.split(r"\n## ", text, flags=re.IGNORECASE)
    title_slide_title = None
    title_slide_subtitle = None
    content_slides = []

    for i, block in enumerate(parts):
        block = block.strip()
        if not block:
            continue
        lines = [ln.strip() for ln in block.split("\n") if ln.strip() and ln.strip() != "---"]

        if i == 0:
            # First block: may be "# Main Title\n**Subtitle**" or similar
            first_line = lines[0] if lines else ""
            first_line = re.sub(r"^#\s*", "", first_line)
            title_slide_title = _strip_md(first_line)
            rest = [ _strip_md(ln) for ln in lines[1:3] if ln and not ln.startswith("---") ]
            if rest:
                title_slide_subtitle = " | ".join(rest) if len(rest) > 1 else rest[0]
            continue

        # Section: first line is slide title, rest is body
        slide_title = _strip_md(lines[0]) if lines else "Slide"
        bullets = []
        in_table = False
        for ln in lines[1:]:
            ln = ln.strip()
            if not ln or ln == "---":
                continue
            if re.match(r"^\|?\s*[-:]+\s*\|", ln):  # table separator
                in_table = True
                continue
            if ln.startswith("|") and "|" in ln[1:]:
                cells = [ c.strip() for c in ln.split("|") if c.strip() ]
                if len(cells) >= 2 and cells[0].lower() != "source" and cells[0].lower() != "description":
                    bullets.append(f"{_strip_md(cells[0])}: {_strip_md(cells[1])}")
                in_table = True
                continue
            if ln.startswith("- "):
                bullets.append(_strip_md(ln[2:]))
            elif ln.startswith("* "):
                bullets.append(_strip_md(ln[2:]))
            else:
                cleaned = _strip_md(ln)
                if cleaned and not cleaned.startswith("---"):
                    bullets.append(cleaned)
        if slide_title or bullets:
            content_slides.append((slide_title, bullets))

    return title_slide_title, title_slide_subtitle, content_slides


def add_title_slide(prs, title, subtitle=""):
    """Add a title slide."""
    slide_layout = prs.slide_layouts[6]  # Blank
    slide = prs.slides.add_slide(slide_layout)
    left, top, width, height = Inches(0.5), Inches(2), Inches(9), Inches(1.2)
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(44)
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER
    if subtitle:
        left, top, width, height = Inches(0.5), Inches(3.3), Inches(9), Inches(1)
        tx2 = slide.shapes.add_textbox(left, top, width, height)
        p2 = tx2.text_frame.paragraphs[0]
        p2.text = subtitle
        p2.font.size = Pt(24)
        p2.alignment = PP_ALIGN.CENTER
    _add_logo(slide, prs)
    return slide


def add_content_slide(prs, title, bullets, subbullets=None):
    """Add a content slide with title and bullet list."""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    # Title
    left, top, width, height = Inches(0.5), Inches(0.4), Inches(9), Inches(0.8)
    tx = slide.shapes.add_textbox(left, top, width, height)
    p = tx.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    # Body
    left, top, width, height = Inches(0.5), Inches(1.3), Inches(9), Inches(5.5)
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = bullet
        p.font.size = Pt(18)
        p.level = 0
        p.space_after = Pt(6)
    if subbullets:
        for sub in subbullets:
            p = tf.add_paragraph()
            p.text = sub
            p.font.size = Pt(14)
            p.level = 1
            p.space_after = Pt(4)
    _add_logo(slide, prs)
    return slide


def add_two_column_slide(prs, title, left_bullets, right_bullets):
    """Add a slide with two columns of bullets."""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    left, top, width, height = Inches(0.5), Inches(0.4), Inches(9), Inches(0.8)
    tx = slide.shapes.add_textbox(left, top, width, height)
    p = tx.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    # Left column
    left, top, width, height = Inches(0.5), Inches(1.3), Inches(4.2), Inches(5.5)
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(left_bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = bullet
        p.font.size = Pt(16)
        p.level = 0
        p.space_after = Pt(4)
    # Right column
    left, top, width, height = Inches(5), Inches(1.3), Inches(4.2), Inches(5.5)
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(right_bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = bullet
        p.font.size = Pt(16)
        p.level = 0
        p.space_after = Pt(4)
    _add_logo(slide, prs)
    return slide


def build_presentation_from_md(prs, md_path, out_path):
    """Build slides from a markdown file."""
    title_text, subtitle_text, content_slides = parse_md_to_slides(md_path)
    if title_text:
        add_title_slide(prs, title_text, subtitle_text or "")
    for slide_title, bullets in content_slides:
        if not bullets:
            add_content_slide(prs, slide_title, [""])
        else:
            add_content_slide(prs, slide_title, bullets)
    prs.save(str(out_path))
    print(f"Saved: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Create Jana Earth Data PowerPoint")
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input .md file; if set, build presentation from markdown (output defaults to same dir, .pptx)",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output .pptx path (default: business_docs/Jana_Earth_Data_Presentation.pptx, or input dir when using --input)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    if args.output:
        out_path = Path(args.output)
    else:
        if args.input:
            inp = Path(args.input)
            out_path = inp.parent / (inp.stem + ".pptx")
        else:
            out_path = repo_root / "business_docs" / "Jana_Earth_Data_Presentation.pptx"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    if args.input:
        build_presentation_from_md(prs, args.input, out_path)
        return 0

    # Default deck: Slide 1: Title
    add_title_slide(
        prs,
        "Jana Earth Data",
        "Seeing the Planet Clearly to Protect It\nOne Planet. One API.",
    )

    # Slide 2: The Problem
    add_content_slide(
        prs,
        "The Problem We're Solving",
        [
            "Environmental data is scattered across dozens of sources, formats, and standards.",
            "Researchers and organizations spend more time wrangling data than using it.",
            "The information exists to understand our planet's health—it's just almost impossible to access.",
        ],
    )

    # Slide 3: What Jana Does
    add_content_slide(
        prs,
        "What Jana Does",
        [
            "Jana Earth Data brings clarity to climate and environmental data.",
            "We collect the world's best environmental datasets, clean and standardize them, and make them accessible through a single, unified platform.",
            "We integrate data from:",
        ],
        [
            "Ground-level air quality monitors (what people actually breathe)",
            "Satellite systems (GHG emissions from facilities worldwide)",
            "Scientific databases (decades of atmospheric research)",
        ],
    )

    # Slide 4: Data Sources
    add_two_column_slide(
        prs,
        "Integrated Data Sources",
        [
            "Climate TRACE",
            "735,000+ facilities worldwide",
            "Satellite-verified GHG emissions",
            "Asset-level attribution",
            "",
            "OpenAQ",
            "21,000+ monitoring stations",
            "Real-time air quality",
            "Ground-truth exposure data",
        ],
        [
            "EDGAR",
            "Multi-decade global inventories",
            "Gridded emissions (0.1° × 0.1°)",
            "Consistent historical trends",
            "",
            "One API",
            "Single, standardized interface",
            "Spatial-temporal integration",
            "Compliance-ready outputs",
        ],
    )

    # Slide 5: Value for Investors
    add_content_slide(
        prs,
        "For Institutional Investors",
        [
            "Portfolio carbon footprinting with asset-level emissions (Climate TRACE).",
            "Physical risk assessment using real-time air quality (OpenAQ).",
            "Regulatory compliance: TCFD, SFDR, SEC climate disclosure.",
            "Scope 3 estimation and verification against satellite data.",
            "Transparent methodology and auditable data lineage.",
        ],
    )

    # Slide 6: Value for Hedge Funds
    add_content_slide(
        prs,
        "For Hedge Funds",
        [
            "Climate equity long/short: emissions profiles vs. sector peers.",
            "Carbon market trading: facility-level compliance exposure.",
            "ESG event-driven: air quality as leading indicator for regulatory action.",
            "LP reporting and compliance (EU SFDR, TCFD).",
            "API-first design for quantitative strategies and backtesting.",
        ],
    )

    # Slide 7: Value for Commercial Businesses
    add_content_slide(
        prs,
        "For Commercial Businesses",
        [
            "Supply chain sustainability with verified (not self-reported) data.",
            "Facility risk assessment: air quality and emissions trends.",
            "Regulatory compliance and Scope 3 disclosure.",
            "Agriculture, retail, insurance, food & beverage, utilities use cases.",
            "Starting at $500 USD/month for comprehensive environmental intelligence.",
        ],
    )

    # Slide 8: Why Jana
    add_content_slide(
        prs,
        "Why Jana Earth Data",
        [
            "Integrated by design: three complementary datasets in one API.",
            "Transparent methodology: know how data is collected and validated.",
            "Cost-effective: premium environmental intelligence without premium pricing.",
            "Built for compliance: audit-ready data lineage and documentation.",
            "Research-grade quality: trusted by universities and researchers.",
        ],
    )

    # Slide 9: Contact
    add_title_slide(
        prs,
        "Get in Touch",
        "Jana Earth Data\ncontact@janaearthdata.com | www.janaearthdata.com\nFounded 2025 · Kathmandu & United States",
    )

    prs.save(str(out_path))
    print(f"Saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
