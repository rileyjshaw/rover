"""
Test if MIDI device is advertising correctly
"""

import midi
import time

print("=== MIDI Advertising Test ===")
print()

# Initialize
print("1. Initializing MIDI...")
midi.init()
print("   ✓ Initialized")
print()

# Check if connected
print("2. Checking connection status...")
connected = midi.is_connected()
print(f"   Connected: {connected}")
print()

# Wait a bit for advertising to start
print("3. Waiting for advertising to start...")
print("   (BLE advertising should start automatically after init)")
time.sleep(2)

print()
print("4. Device Status:")
print("   - Device should be advertising as 'MicroPython-MIDI'")
print("   - Look for it in your Bluetooth MIDI apps")
print("   - It should appear in the list of available MIDI devices")
print()

# Monitor for connections
print("5. Monitoring for connections...")
print("   Connect from your MIDI app now")
print("   (Press Ctrl+C to stop)")
print()

try:
    for i in range(60):  # Monitor for 6 seconds
        if midi.is_connected():
            print(f"   ✓ Connected! (after {i*0.1:.1f}s)")
            break
        time.sleep(0.1)
    else:
        print("   ⚠ No connection detected")
        print("   - Check if device appears in your MIDI app")
        print("   - Make sure you're looking for BLE MIDI devices")
        print("   - Try restarting your MIDI app")
except KeyboardInterrupt:
    print("   Interrupted")

print()
print("=== Test Complete ===")
print()
print("If the device doesn't appear:")
print("1. Check that midi.init() completed successfully")
print("2. Make sure your MIDI app supports BLE MIDI")
print("3. Try restarting the Pico W")
print("4. Check that Bluetooth is enabled on your phone/computer")

