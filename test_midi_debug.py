"""
Debug MIDI advertising - check if device is actually advertising
"""

import midi
import time

print("=== MIDI Advertising Debug ===")
print()

# Initialize
print("1. Initializing MIDI...")
try:
    midi.init()
    print("   ✓ Initialized")
except Exception as e:
    print(f"   ✗ Init failed: {e}")
    import sys
    sys.print_exception(e)
    exit(1)

print()

# Wait for BTstack to be ready
print("2. Waiting for BTstack to be ready...")
print("   (BTstack needs to reach HCI_STATE_WORKING before advertising starts)")
for i in range(20):
    time.sleep(0.5)
    connected = midi.is_connected()
    print(f"   Check {i+1}/20: connected={connected}")
    # After a few seconds, advertising should have started
    if i >= 3:
        print("   → Advertising should be active now")
print()

# Check connection status
print("3. Current status:")
connected = midi.is_connected()
print(f"   Connected: {connected}")
print("   (False is expected - means device is advertising, not connected)")
print()

print("4. Device Information:")
print("   - Device Name: 'MicroPython-MIDI'")
print("   - Service UUID: 03B80E5A-EDE8-4B33-A751-6CE34EC4C700")
print("   - Advertising should be active")
print()

print("5. Troubleshooting:")
print("   - On macOS: Check Audio MIDI Setup > Window > Show MIDI Studio")
print("   - On iOS: AUM should show BLE MIDI devices in MIDI sources")
print("   - Make sure Bluetooth is enabled")
print("   - Try restarting the Pico W and running this script again")
print()

print("6. Monitoring for connection (60s)...")
start_time = time.ticks_ms()
for i in range(600):
    if midi.is_connected():
        elapsed = time.ticks_diff(time.ticks_ms(), start_time) / 1000
        print(f"   ✓ Connected! (after {elapsed:.1f}s)")
        break
    if i % 50 == 0 and i > 0:
        elapsed = time.ticks_diff(time.ticks_ms(), start_time) / 1000
        print(f"   Still waiting... ({elapsed:.1f}s elapsed)")
    time.sleep(0.1)
else:
    print("   ⚠ No connection after 60 seconds")
    print("   → Device may not be advertising correctly")
    print("   → Check BTstack initialization")

print()
print("=== Debug Complete ===")

