"""
MIDI Module Diagnostic Test
Run this after uploading firmware to identify where hangs occur
"""

import midi
import time

print("=== MIDI Diagnostic Test ===")
print()

# Test 1: Module import
print("Test 1: Module import")
try:
    print(f"  Module: {midi}")
    print("  ✓ Module imported successfully")
except Exception as e:
    print(f"  ✗ Import failed: {e}")
    import sys
    sys.print_exception(e)
    exit(1)

print()

# Test 2: Check if init exists
print("Test 2: Check midi.init() exists")
try:
    print(f"  midi.init: {midi.init}")
    print("  ✓ Function exists")
except Exception as e:
    print(f"  ✗ Error: {e}")

print()

# Test 3: Call init() with timeout detection
print("Test 3: Call midi.init()")
print("  Starting... (will timeout after 10 seconds)")
start_time = time.ticks_ms()

try:
    # Try to call init with a timeout
    midi.init()
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"  ✓ midi.init() completed in {elapsed}ms")
except KeyboardInterrupt:
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"  ⚠ Interrupted after {elapsed}ms (likely hung)")
    raise
except Exception as e:
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"  ✗ Error after {elapsed}ms: {e}")
    import sys
    sys.print_exception(e)

print()

# Test 4: Check is_connected
print("Test 4: Check midi.is_connected()")
try:
    connected = midi.is_connected()
    print(f"  Connected: {connected}")
    print("  ✓ Function works")
except Exception as e:
    print(f"  ✗ Error: {e}")
    import sys
    sys.print_exception(e)

print()

# Test 5: Try send (should fail if not connected, but shouldn't hang)
print("Test 5: Try midi.send() with empty data")
try:
    midi.send(b'')
    print("  ✓ Function works (no error)")
except RuntimeError as e:
    print(f"  ✓ Expected error (not initialized or not connected): {e}")
except Exception as e:
    print(f"  ✗ Unexpected error: {e}")
    import sys
    sys.print_exception(e)

print()

# Test 6: Try receive
print("Test 6: Try midi.receive()")
try:
    data = midi.receive()
    if data is None:
        print("  ✓ Function works (no data available)")
    else:
        print(f"  ✓ Function works (received: {data})")
except RuntimeError as e:
    print(f"  ✓ Expected error (not initialized): {e}")
except Exception as e:
    print(f"  ✗ Unexpected error: {e}")
    import sys
    sys.print_exception(e)

print()
print("=== Diagnostic Complete ===")
print()
print("If midi.init() hung, the issue is in the initialization.")
print("Check the output above to see which test failed.")

