"""
Step-by-step MIDI test - run each command manually in REPL
Copy and paste one section at a time to isolate the hang
"""

# STEP 1: Import (should be fast)
print("=== STEP 1: Import ===")
import midi
print("✓ Imported")

# STEP 2: Check module attributes
print("\n=== STEP 2: Check attributes ===")
print(f"midi.init: {midi.init}")
print(f"midi.is_connected: {midi.is_connected}")
print("✓ Attributes accessible")

# STEP 3: Call init() - THIS IS WHERE IT MIGHT HANG
print("\n=== STEP 3: Call midi.init() ===")
print("Starting init()...")
import time
start = time.ticks_ms()
midi.init()  # <-- If it hangs, it's here
elapsed = time.ticks_diff(time.ticks_ms(), start)
print(f"✓ Init completed in {elapsed}ms")

# STEP 4: Check connection status
print("\n=== STEP 4: Check connection ===")
connected = midi.is_connected()
print(f"Connected: {connected}")

# STEP 5: Try to send
print("\n=== STEP 5: Try send ===")
try:
    midi.send(b'\x90\x3C\x7F')  # Note On, C4, velocity 127
    print("✓ Send succeeded")
except Exception as e:
    print(f"Send error: {e}")

# STEP 6: Try to receive
print("\n=== STEP 6: Try receive ===")
data = midi.receive()
if data:
    print(f"Received: {data}")
else:
    print("No data (expected if not connected)")

print("\n=== All steps complete ===")

