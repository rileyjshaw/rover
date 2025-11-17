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

# Clean up old files and directories
echo "  Cleaning up old files..."
# Remove entire lib directory to ensure clean slate (removes all old files including renamed ones)
mpremote fs rm -r :lib 2>/dev/null || true

# Create lib directory on device (using uos which is MicroPython compatible)
echo "  Creating lib directory structure..."
mpremote exec "import uos; uos.mkdir('lib')" 2>/dev/null || true

# Create lib/instruments directory
mpremote exec "import uos; uos.mkdir('lib/instruments')" 2>/dev/null || true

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

echo "  → lib/instrument.py"
mpremote cp "$SCRIPT_DIR/lib/instrument.py" :lib/instrument.py

echo "  → lib/sequencer.py"
mpremote cp "$SCRIPT_DIR/lib/sequencer.py" :lib/sequencer.py

echo "  → lib/rover.py"
mpremote cp "$SCRIPT_DIR/lib/rover.py" :lib/rover.py

# Upload instruments
echo "  → lib/instruments/__init__.py"
mpremote cp "$SCRIPT_DIR/lib/instruments/__init__.py" :lib/instruments/__init__.py

echo "  → lib/instruments/red_instrument.py"
mpremote cp "$SCRIPT_DIR/lib/instruments/red_instrument.py" :lib/instruments/red_instrument.py

echo "  → lib/instruments/green_instrument.py"
mpremote cp "$SCRIPT_DIR/lib/instruments/green_instrument.py" :lib/instruments/green_instrument.py

echo "  → lib/instruments/purple_instrument.py"
mpremote cp "$SCRIPT_DIR/lib/instruments/purple_instrument.py" :lib/instruments/purple_instrument.py

echo ""
echo "✓ Upload complete!"
echo ""
echo "To run, connect via Thonny or REPL and execute:"
echo "  import main"

