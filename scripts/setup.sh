#!/bin/bash
# Setup script for md_to_docx converter
# Creates virtual environment and installs dependencies

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

echo "=================================="
echo "MD to DOCX Converter Setup"
echo "=================================="

# Create virtual environment
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
    echo "✓ Virtual environment created at $VENV_DIR"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip -q
pip install -r "$SCRIPT_DIR/requirements.txt" -q
echo "✓ Dependencies installed"

echo ""
echo "=================================="
echo "Setup complete!"
echo "=================================="
echo ""
echo "Usage:"
echo "  1. Activate the virtual environment:"
echo "     source $VENV_DIR/bin/activate"
echo ""
echo "  2. Run the converter:"
echo "     python $SCRIPT_DIR/md_to_docx.py <path>"
echo ""
echo "Examples:"
echo "     python $SCRIPT_DIR/md_to_docx.py document.md"
echo "     python $SCRIPT_DIR/md_to_docx.py ./business_docs/"
echo ""
