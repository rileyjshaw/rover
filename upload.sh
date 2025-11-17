#!/bin/bash
# Upload Python files to Pico W via mpremote
# Usage: ./upload.sh

set -e

# Check if mpremote is installed
if ! command -v mpremote &> /dev/null; then
    echo "mpremote not found. Installing..."
    python3 -m pip install mpremote
fi

# Get absolute path to script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Uploading files to Pico W..."
echo ""

# Create lib directory on device (using uos which is MicroPython compatible)
echo "  Creating lib directory..."
mpremote exec "import uos; uos.mkdir('lib')" 2>/dev/null || true

# Upload main.py
echo "  → main.py"
mpremote cp "$SCRIPT_DIR/main.py" :main.py

# Upload library files
echo "  → lib/__init__.py"
mpremote cp "$SCRIPT_DIR/lib/__init__.py" :lib/__init__.py

echo "  → lib/unicorn_display.py"
mpremote cp "$SCRIPT_DIR/lib/unicorn_display.py" :lib/unicorn_display.py

echo "  → lib/midi_tools.py"
mpremote cp "$SCRIPT_DIR/lib/midi_tools.py" :lib/midi_tools.py

echo ""
echo "✓ Upload complete!"
echo ""
echo "To run, connect via Thonny or REPL and execute:"
echo "  import main"

