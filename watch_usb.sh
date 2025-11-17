#!/bin/bash
# Watch for USB device connections in real-time

echo "Watching for USB device connections..."
echo "Plug/unplug your Pico W now..."
echo "Press Ctrl+C to stop"
echo ""

while true; do
    # Check for serial port
    SERIAL=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
    if [ -n "$SERIAL" ]; then
        echo "[$(date +%H:%M:%S)] ✓ Serial port: $SERIAL"
    fi
    
    # Check for USB drive
    DRIVE=$(ls /Volumes/ 2>/dev/null | grep -i "rpi\|pico" | head -1)
    if [ -n "$DRIVE" ]; then
        echo "[$(date +%H:%M:%S)] ✓ USB drive: /Volumes/$DRIVE"
    fi
    
    sleep 1
done
