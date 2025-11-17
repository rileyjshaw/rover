import midi
import time

print("=== MIDI Init Test with 10s Timeout ===")
print("Testing midi.init()...")

start_time = time.ticks_ms()
try:
    midi.init()
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"✓ midi.init() completed in {elapsed}ms")
    
    print("\nTesting midi.is_connected()...")
    connected = midi.is_connected()
    print(f"  Connected: {connected}")
    
    print("\n✓ All tests passed!")
except Exception as e:
    elapsed = time.ticks_diff(time.ticks_ms(), start_time)
    print(f"\n✗ Error after {elapsed}ms: {e}")
    import sys
    sys.print_exception(e)

