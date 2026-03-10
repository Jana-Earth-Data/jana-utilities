#!/usr/bin/env python3
"""
Markdown to DOCX Converter
--------------------------
Converts Markdown files to Microsoft Word (.docx) format using pypandoc.

Usage:
    python md_to_docx.py <path>           # Convert single file or all .md files in folder
    python md_to_docx.py <path> -o <out>  # Specify output file/folder
    
Examples:
    python md_to_docx.py document.md
    python md_to_docx.py document.md -o output.docx
    python md_to_docx.py ./business_docs/
    python md_to_docx.py ./business_docs/ -o ./docx_output/
"""

import argparse
import sys
from pathlib import Path

try:
    import pypandoc
except ImportError:
    print("Error: pypandoc package not installed.")
    print("Run: pip install pypandoc_binary")
    sys.exit(1)


def convert_file(input_path: Path, output_path: Path) -> bool:
    """Convert a single Markdown file to DOCX."""
    try:
        pypandoc.convert_file(
            str(input_path),
            'docx',
            outputfile=str(output_path),
            extra_args=['--standalone']
        )
        print(f"✓ Converted: {input_path.name} → {output_path.name}")
        return True
    except Exception as e:
        print(f"✗ Failed: {input_path.name} - {e}")
        return False


def convert_folder(input_folder: Path, output_folder: Path) -> tuple[int, int]:
    """Convert all Markdown files in a folder to DOCX."""
    # Create output folder if it doesn't exist
    output_folder.mkdir(parents=True, exist_ok=True)
    
    # Find all .md files
    md_files = list(input_folder.glob("*.md"))
    
    if not md_files:
        print(f"No .md files found in {input_folder}")
        return 0, 0
    
    print(f"Found {len(md_files)} Markdown file(s) in {input_folder}\n")
    
    success_count = 0
    fail_count = 0
    
    for md_file in sorted(md_files):
        output_file = output_folder / f"{md_file.stem}.docx"
        if convert_file(md_file, output_file):
            success_count += 1
        else:
            fail_count += 1
    
    return success_count, fail_count


def main():
    parser = argparse.ArgumentParser(
        description="Convert Markdown files to Microsoft Word (.docx) format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.md                    Convert single file (output: document.docx)
  %(prog)s document.md -o report.docx     Convert with custom output name
  %(prog)s ./docs/                        Convert all .md files in folder
  %(prog)s ./docs/ -o ./docx_output/      Convert folder with custom output location
        """
    )
    parser.add_argument(
        "path",
        type=str,
        help="Path to a Markdown file or folder containing .md files"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Output file path (for single file) or folder (for batch conversion)"
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.path).resolve()
    
    if not input_path.exists():
        print(f"Error: Path does not exist: {input_path}")
        sys.exit(1)
    
    # Single file conversion
    if input_path.is_file():
        if input_path.suffix.lower() != ".md":
            print(f"Error: File is not a Markdown file: {input_path}")
            sys.exit(1)
        
        if args.output:
            output_path = Path(args.output).resolve()
        else:
            output_path = input_path.with_suffix(".docx")
        
        success = convert_file(input_path, output_path)
        sys.exit(0 if success else 1)
    
    # Folder conversion
    elif input_path.is_dir():
        if args.output:
            output_folder = Path(args.output).resolve()
        else:
            output_folder = input_path  # Same folder as input
        
        success, failed = convert_folder(input_path, output_folder)
        
        print(f"\n{'='*40}")
        print(f"Conversion complete: {success} succeeded, {failed} failed")
        
        if output_folder != input_path:
            print(f"Output folder: {output_folder}")
        
        sys.exit(0 if failed == 0 else 1)
    
    else:
        print(f"Error: Path is neither a file nor directory: {input_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()
