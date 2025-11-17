"""
Full MIDI Test - Tests actual BLE MIDI functionality
This tests advertising, connection, and data transfer
"""

import midi
import time

print("=== Full MIDI Test ===")
print()

# Initialize
print("1. Initializing MIDI...")
midi.init()
print("   ✓ Initialized")
print()

# Check initial state
print("2. Checking initial state...")
connected = midi.is_connected()
print(f"   Connected: {connected}")
print("   (Should be False - no device connected yet)")
print()

# Start monitoring for connections
print("3. Monitoring for BLE MIDI connections...")
print("   Connect a MIDI device/app to 'MicroPython-MIDI'")
print("   (Press Ctrl+C to stop)")
print()

start_time = time.ticks_ms()
last_check = start_time
connection_timeout = 30000  # 30 seconds

try:
    while True:
        current_time = time.ticks_ms()
        elapsed = time.ticks_diff(current_time, start_time)
        
        # Check connection status every second
        if time.ticks_diff(current_time, last_check) > 1000:
            last_check = current_time
            if midi.is_connected():
                print(f"   ✓ Connected! (after {elapsed}ms)")
                break
            else:
                print(f"   Waiting... ({elapsed}ms elapsed)")
        
        # Check for incoming MIDI data
        data = midi.receive()
        if data:
            print(f"   Received MIDI: {data.hex()}")
        
        # Timeout after 30 seconds
        if elapsed > connection_timeout:
            print(f"   ⚠ Timeout after {elapsed}ms - no connection")
            print("   (This is normal if no device connected)")
            break
        
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n   Interrupted by user")
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"   (Ran for {elapsed}ms)")

print()

# If connected, test sending
if midi.is_connected():
    print("4. Testing MIDI send...")
    print("   Sending: Note On C4, velocity 100")
    try:
        midi.send(bytes([0x90, 60, 100]))  # Note On, C4, velocity 100
        print("   ✓ Send succeeded")
    except Exception as e:
        print(f"   ✗ Send failed: {e}")
    
    print()
    print("5. Monitoring for incoming MIDI...")
    print("   Send some MIDI from your device/app")
    print("   (Press Ctrl+C to stop)")
    print()
    
    try:
        for i in range(50):  # Check for 5 seconds
            data = midi.receive()
            if data:
                print(f"   Received: {data.hex()} ({len(data)} bytes)")
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("   Interrupted")

print()
print("=== Test Complete ===")

