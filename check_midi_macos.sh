#!/bin/bash
# Check for BLE MIDI devices on macOS

echo "=== Checking for BLE MIDI devices on macOS ==="
echo ""

# Check if Bluetooth is enabled
echo "1. Checking Bluetooth status..."
if system_profiler SPBluetoothDataType | grep -q "Bluetooth Power: On"; then
    echo "   ✓ Bluetooth is ON"
else
    echo "   ✗ Bluetooth is OFF - turn it on in System Settings"
    exit 1
fi

echo ""

# Check Audio MIDI Setup
echo "2. Audio MIDI Setup:"
echo "   Open: Applications > Utilities > Audio MIDI Setup"
echo "   Then: Window > Show MIDI Studio"
echo "   Look for 'MicroPython-MIDI' in the device list"
echo ""

# Check for BLE devices using system_profiler
echo "3. Scanning for BLE devices..."
echo "   (This shows all BLE devices, not just MIDI)"
system_profiler SPBluetoothDataType 2>/dev/null | grep -A 5 "Name:" | head -20

echo ""
echo "4. Using bluetoothctl (if available):"
if command -v bluetoothctl &> /dev/null; then
    echo "   Run: bluetoothctl scan on"
    echo "   Look for 'MicroPython-MIDI'"
else
    echo "   bluetoothctl not available (install via Homebrew: brew install blueutil)"
fi

echo ""
echo "5. Using system logs:"
echo "   Run: log show --predicate 'subsystem == \"com.apple.bluetooth\"' --last 1m | grep -i midi"
echo "   This shows recent Bluetooth activity"

echo ""
echo "=== Tips ==="
echo "- Make sure the Pico W has run midi.init()"
echo "- Wait 5-10 seconds after init for advertising to start"
echo "- Try restarting Bluetooth: System Settings > Bluetooth > Turn Off, then On"
echo "- Some apps need to be restarted to see new BLE MIDI devices"


