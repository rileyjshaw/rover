#!/bin/bash
# Script to test Pico W connection and run safe REPL commands

echo "=== Pico W Connection Test ==="
echo ""

# Step 1: Check if device is detected
echo "Step 1: Checking for Pico W device..."
DEVICE=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
if [ -z "$DEVICE" ]; then
    echo "✗ No Pico W device found at /dev/cu.usbmodem*"
    echo ""
    echo "Try:"
    echo "  1. Unplug and replug the USB cable"
    echo "  2. Hold BOOTSEL button and plug in USB (for recovery)"
    echo "  3. Check: ls /dev/cu.* | grep -i usb"
    exit 1
else
    echo "✓ Found device: $DEVICE"
fi

echo ""
echo "Step 2: Testing serial connection..."
echo "  (This will open a serial connection - press Ctrl+] to exit)"
echo ""
echo "Commands to try in REPL:"
echo "  >>> import machine"
echo "  >>> import time"
echo "  >>> import pico_unicorn"
echo "  >>> pico_unicorn.WIDTH"
echo "  >>> pico_unicorn.HEIGHT"
echo "  >>> # DO NOT run pico_unicorn.init() - it will hang"
echo ""
echo "Opening serial connection in 3 seconds..."
sleep 3

# Use screen or minicom to connect
if command -v screen &> /dev/null; then
    echo "Using 'screen' to connect..."
    screen "$DEVICE" 115200
elif command -v minicom &> /dev/null; then
    echo "Using 'minicom' to connect..."
    minicom -D "$DEVICE" -b 115200
else
    echo "Neither 'screen' nor 'minicom' found."
    echo "Install one of them, or use Thonny's REPL"
    echo ""
    echo "To install screen: brew install screen"
    echo "To install minicom: brew install minicom"
fi

