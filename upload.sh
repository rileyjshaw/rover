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

# Clean up old files and directories. mpremote soft-resets the board when the
# session ends, so allow USB serial time to reconnect before uploading.
echo "  Cleaning up old files..."
mpremote connect auto fs rm -r :lib 2>/dev/null || true
sleep 3

# Copy the whole library in one session so newly added modules cannot be omitted
# and the board does not reset between individual files.
echo "  → main.py and lib/"
mpremote connect auto \
    fs cp -r "$SCRIPT_DIR/lib" : + \
    fs cp "$SCRIPT_DIR/main.py" :main.py + \
    reset

echo ""
echo "✓ Upload complete!"
