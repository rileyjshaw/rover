#!/bin/bash
# Test MIDI init with 10 second timeout

PORT="/dev/cu.usbmodem11101"
BAUD=115200

echo "Connecting to $PORT at $BAUD..."
echo "Running MIDI init test (10s timeout)..."
echo ""

# Create test script
cat > /tmp/midi_test.py << 'EOF'
import midi
import time

print("=== MIDI Init Test ===")
print("Starting midi.init()...")
start = time.ticks_ms()

try:
    midi.init()
    elapsed = time.ticks_diff(time.ticks_ms(), start)
    print(f"SUCCESS: Completed in {elapsed}ms")
    print(f"is_connected: {midi.is_connected()}")
except Exception as e:
    elapsed = time.ticks_diff(time.ticks_ms(), start)
    print(f"ERROR after {elapsed}ms: {e}")
    import sys
    sys.print_exception(e)

print("Test complete.")
EOF

# Send test script via screen with timeout
timeout 15 screen -L -Logfile /tmp/screen.log $PORT $BAUD << EOF
exec $(cat /tmp/midi_test.py)

EOF

# Check results
if grep -q "SUCCESS" /tmp/screen.log 2>/dev/null; then
    echo "✓ Test passed!"
    cat /tmp/screen.log
elif grep -q "ERROR" /tmp/screen.log 2>/dev/null; then
    echo "✗ Test failed with error:"
    cat /tmp/screen.log
else
    echo "⚠ Test may have hung (no output after 15s)"
    cat /tmp/screen.log 2>/dev/null || echo "No log file"
fi

