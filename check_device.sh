#!/bin/bash
# Quick script to check for Pico W device

echo "=== Checking for Pico W Device ==="
echo ""

# Check for serial port
echo "1. Checking for serial port (MicroPython mode)..."
SERIAL=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
if [ -n "$SERIAL" ]; then
    echo "   ✓ Found serial port: $SERIAL"
else
    echo "   ✗ No serial port found"
fi

# Check for USB drive (BOOTSEL mode)
echo ""
echo "2. Checking for USB drive (BOOTSEL mode)..."
DRIVE=$(ls /Volumes/ 2>/dev/null | grep -i "rpi\|pico" | head -1)
if [ -n "$DRIVE" ]; then
    echo "   ✓ Found USB drive: /Volumes/$DRIVE"
else
    echo "   ✗ No USB drive found"
fi

# Check USB devices
echo ""
echo "3. Checking USB devices..."
USB_INFO=$(system_profiler SPUSBDataType 2>/dev/null | grep -A 5 -i "raspberry\|rp2040\|pico" | head -10)
if [ -n "$USB_INFO" ]; then
    echo "   ✓ USB device detected:"
    echo "$USB_INFO" | sed 's/^/      /'
else
    echo "   ✗ No matching USB device in system profiler"
fi

echo ""
if [ -z "$SERIAL" ] && [ -z "$DRIVE" ] && [ -z "$USB_INFO" ]; then
    echo "⚠️  No Pico W detected. Try:"
    echo "   - Different USB port (prefer USB 2.0)"
    echo "   - Different USB cable (must support data)"
    echo "   - Unplug and replug"
    echo "   - Hold BOOTSEL while plugging in"
else
    echo "✓ Device detected!"
fi



