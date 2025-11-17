"""
Minimal test for MIDI module
Tests both BLE MIDI and USB MIDI host functionality
"""

import midi
import time

print("=== MIDI Module Test ===")
print()

# Test 1: Check if module is available
print("Test 1: Module import")
print(f"  Module: {midi}")
print("✓ Module imported")
print()

# Test 2: Initialize MIDI
print("Test 2: Initializing MIDI...")
try:
    midi.init()
    print("✓ MIDI initialized")
except Exception as e:
    print(f"✗ Init failed: {e}")
    import sys
    sys.print_exception(e)
    print()
    print("Continuing anyway...")
print()

# Test 3: Check connection status
print("Test 3: Checking connection status...")
try:
    connected = midi.is_connected()
    print(f"  Connected: {connected}")
    if connected:
        print("✓ MIDI device is connected!")
    else:
        print("  (No MIDI device connected yet)")
except Exception as e:
    print(f"✗ Error checking connection: {e}")
print()

# Test 4: Try to receive MIDI data (non-blocking)
print("Test 4: Checking for incoming MIDI data...")
print("  (Send some MIDI from your computer/device)")
try:
    data = midi.receive()
    if data:
        print(f"✓ Received MIDI data: {data}")
    else:
        print("  (No data received yet - this is normal if nothing is sending)")
except Exception as e:
    print(f"✗ Error receiving: {e}")
print()

# Test 5: Try to send MIDI data
print("Test 5: Sending test MIDI message...")
print("  (Note On: C4, velocity 100)")
try:
    # MIDI Note On: channel 0, note 60 (C4), velocity 100
    midi.send([0x90, 60, 100])
    print("✓ MIDI message sent")
except Exception as e:
    print(f"✗ Error sending: {e}")
    import sys
    sys.print_exception(e)
print()

print("=== Test Complete ===")
print()
print("To monitor MIDI in real-time, run:")
print("  while True:")
print("      data = midi.receive()")
print("      if data: print(data)")
print("      time.sleep(0.01)")

