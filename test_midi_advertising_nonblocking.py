"""
Test MIDI advertising without blocking the BTstack run loop
"""

import midi
import time

print("=== MIDI Advertising Test (Non-blocking) ===")
print()

# Initialize
print("1. Initializing MIDI...")
midi.init()
print("   ✓ Initialized")
print()

# Wait using small delays to allow BTstack to run
print("2. Waiting for advertising to start (non-blocking)...")
print("   (Using small delays to keep BTstack run loop active)")
for i in range(50):  # 5 seconds total
    time.sleep(0.1)  # Small delay - BTstack can still run
    if i % 10 == 0:
        print(f"   {i/10:.1f}s...")
print()

print("3. Status check:")
print(f"   is_connected: {midi.is_connected()}")
print("   (False = advertising, True = connected)")
print()

print("4. Device should now be advertising as 'MicroPython-MIDI'")
print("   Keep this script running to maintain advertising!")
print()

print("5. Monitoring for connection (60s)...")
print("   Connect from your MIDI app now")
print("   (Press Ctrl+C to stop)")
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
        print("   → But device should still be advertising")
except KeyboardInterrupt:
    print("   Interrupted")

print()
print("=== Test Complete ===")
print("NOTE: Keep the script running to maintain advertising!")
print("If you exit, advertising may stop.")

