"""
Check if MIDI advertising is actually enabled
IMPORTANT: Keep this script running to maintain advertising!
"""

import midi
import time

print("=== MIDI Advertising Check ===")
print()

# Initialize
print("1. Initializing MIDI...")
midi.init()
print("   ✓ Initialized")
print()

# Wait a bit using small delays to keep BTstack active
print("2. Waiting for advertising to start...")
print("   (Using small delays to keep BTstack run loop active)")
for i in range(10):
    time.sleep(0.5)  # Small delay - allows BTstack to run
    if i % 2 == 0:
        print(f"   {i*0.5:.1f}s...")
print()

print("3. Status check:")
print(f"   is_connected: {midi.is_connected()}")
print("   (False = advertising, True = connected)")
print()

print("4. Device should now be advertising as 'MicroPython-MIDI'")
print()
print("5. On macOS, check:")
print("   - Audio MIDI Setup > Window > Show MIDI Studio")
print("   - Look for 'MicroPython-MIDI' in BLE MIDI devices")
print()
print("6. On iOS (AUM), check:")
print("   - MIDI Sources section")
print("   - Look for 'MicroPython-MIDI'")
print()
print("=== IMPORTANT ===")
print("Keep this script running to maintain advertising!")
print("If you exit, advertising may stop.")
print()
print("Monitoring for connection (60s)...")
print("(Press Ctrl+C to stop)")
print()

try:
    start_time = time.ticks_ms()
    for i in range(600):  # 60 seconds
        if midi.is_connected():
            elapsed = time.ticks_diff(time.ticks_ms(), start_time) / 1000
            print(f"   ✓ Connected! (after {elapsed:.1f}s)")
            break
        if i % 50 == 0 and i > 0:
            elapsed = time.ticks_diff(time.ticks_ms(), start_time) / 1000
            print(f"   Still waiting... ({elapsed:.1f}s elapsed)")
        time.sleep(0.1)  # Small delay to keep BTstack active
    else:
        print("   ⚠ No connection after 60 seconds")
        print("   → But device should still be advertising if script is running")
except KeyboardInterrupt:
    print("   Interrupted")

print()
print("=== Test Complete ===")
print("NOTE: Advertising stops when script exits!")

