#!/usr/bin/env python3
"""Add logo header and copyright footer to in-scope markdown files. Excludes budget, To Do, reports, scripts, timeline, website."""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE = "2026-02-09"

EXCLUDE_DIRS = {"budget", "To Do", "reports", "scripts", "timeline", "website"}
EXCLUDE_FILES = {"document_inventory_20260209.md"}


def logo_path_from_doc_path(doc_path: str) -> str:
    depth = doc_path.count("/")
    return "../" * depth + "logos/green_logo.png"


def make_header(logo_rel: str) -> str:
    return f'''<table width="100%" border="0" cellpadding="0" cellspacing="0" style="border: none;"><tr>
<td align="left"><img src="{logo_rel}" alt="Jana" width="120"/></td>
<td align="right">info@jana.earth</td>
</tr></table>

---

'''


def make_footer(doc_path: str) -> str:
    return f'''

---

<p align="center"><small>Jana Earth Data Nepal Pvt. Ltd © 2026 · {doc_path} · {DATE}</small></p>
'''


def main():
    os.chdir(ROOT)
    count = 0
    for dirpath, _dirnames, filenames in os.walk("."):
        dirname = dirpath.lstrip("./")
        if dirname and any(d in dirname.split("/") for d in EXCLUDE_DIRS):
            continue
        for name in filenames:
            if not name.endswith(".md") or name in EXCLUDE_FILES:
                continue
            path = os.path.join(dirpath, name).lstrip("./")
            full = os.path.join(ROOT, path)
            with open(full, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            if "Jana Earth Data Nepal Pvt. Ltd © 2026" in content:
                print(f"Skip (already branded): {path}")
                continue
            logo_rel = logo_path_from_doc_path(path)
            doc_path = path  # repo-relative for footer
            new_content = make_header(logo_rel) + content.rstrip() + make_footer(doc_path)
            with open(full, "w", encoding="utf-8") as f:
                f.write(new_content)
            print(f"Branded: {path}")
            count += 1
    print(f"\nDone. Branded {count} files.")


if __name__ == "__main__":
    main()
