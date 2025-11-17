"""
MIDI + Pico Unicorn Demo
- Initializes MIDI and Pimoroni's Pico Unicorn module
- Shows an animation while waiting for BLE MIDI connection
- Sends random C2-major notes once connected
"""

import random
import time

import midi
from picounicorn import PicoUnicorn

C2_MAJOR_NOTES = [36, 38, 40, 41, 43, 45, 47, 48]
NOTE_NAME_LOOKUP = {
    36: "C2",
    38: "D2",
    40: "E2",
    41: "F2",
    43: "G2",
    45: "A2",
    47: "B2",
    48: "C3",
}

print("=== MIDI + Pico Unicorn Demo ===")
print()

# -----------------------------------------------------------------------------
# Pico Unicorn setup
# -----------------------------------------------------------------------------
print("1. Initializing Pico Unicorn...")
try:
    picounicorn = PicoUnicorn()
    WIDTH = picounicorn.get_width()
    HEIGHT = picounicorn.get_height()
    print("   ✓ Pico Unicorn initialized")
except Exception as exc:
    print(f"   ✗ Display unavailable: {exc}")
    picounicorn = None
    WIDTH, HEIGHT = 16, 7

print()

# -----------------------------------------------------------------------------
# MIDI setup
# -----------------------------------------------------------------------------
print("2. Initializing MIDI...")
try:
    midi.init()
    print("   ✓ MIDI initialized")
except Exception as exc:
    print(f"   ✗ MIDI init failed: {exc}")
    import sys

    sys.print_exception(exc)
    raise SystemExit(1)

print()


# -----------------------------------------------------------------------------
# Display helpers
# -----------------------------------------------------------------------------
# Color mapping for each note in C2 Major scale
NOTE_COLORS = [
    (255, 0, 0),      # C2 - Red
    (255, 128, 0),    # D2 - Orange
    (255, 255, 0),    # E2 - Yellow
    (0, 255, 0),      # F2 - Green
    (0, 255, 255),    # G2 - Cyan
    (0, 128, 255),    # A2 - Light Blue
    (128, 0, 255),    # B2 - Purple
    (255, 0, 255),    # C3 - Magenta
]

# Default color (white/yellow) when no note is active
DEFAULT_COLOR = (255, 255, 200)

current_note_index = None  # Track which note is currently active


def draw_bounce_frame(position, color=None):
    """Draw a bouncing vertical line at the given position with the given color."""
    if not picounicorn:
        return
    
    if color is None:
        color = DEFAULT_COLOR
    
    r, g, b = color
    picounicorn.clear()
    for y in range(HEIGHT):
        picounicorn.set_pixel(position, y, r, g, b)


# Animation state (shared with main loop)
anim_pos = 0
anim_direction = 1
anim_last_update = time.ticks_ms()
ANIM_FRAME_DELAY_MS = 30  # Fast bouncing (~33 fps)

def update_animation():
    """Update animation frame - call this frequently in main loop."""
    global anim_pos, anim_direction, anim_last_update
    
    if not picounicorn:
        return
    
    now = time.ticks_ms()
    if time.ticks_diff(now, anim_last_update) >= ANIM_FRAME_DELAY_MS:
        # Get color based on current note, or use default
        if current_note_index is not None and 0 <= current_note_index < len(NOTE_COLORS):
            color = NOTE_COLORS[current_note_index]
        else:
            color = DEFAULT_COLOR
        
        draw_bounce_frame(anim_pos, color)
        
        # Update position
        anim_pos += anim_direction
        if anim_pos <= 0 or anim_pos >= WIDTH - 1:
            anim_direction *= -1
            anim_pos = max(0, min(WIDTH - 1, anim_pos))
        
        anim_last_update = now


def wait_for_connection():
    """Wait for MIDI connection while animation runs (non-blocking)."""
    if not picounicorn:
        print("3. Waiting for MIDI connection (no display available)...")
    else:
        print("3. Waiting for MIDI connection (bouncing line animation running)...")
    
    # Non-blocking wait: just check connection status, animation runs in main loop
    while not midi.is_connected():
        update_animation()  # Keep animation running while waiting
        # No sleep - let main loop handle timing
    
    print("   ✓ Connected!")


# Note state tracking for non-blocking Note On/Off
pending_note_off = None
note_off_time = None
NOTE_OFF_DELAY_MS = 100  # Delay between Note On and Note Off

def send_note_on(note):
    """Send Note On message and schedule Note Off."""
    global pending_note_off, note_off_time
    
    note_on = bytes([0x90, note, 0x64])
    midi.send(note_on)
    
    # Schedule Note Off to be sent after delay
    pending_note_off = bytes([0x80, note, 0x40])
    note_off_time = time.ticks_ms() + NOTE_OFF_DELAY_MS

def process_note_off():
    """Send pending Note Off if delay has elapsed (non-blocking)."""
    global pending_note_off, note_off_time
    
    if pending_note_off is not None and note_off_time is not None:
        now = time.ticks_ms()
        if time.ticks_diff(now, note_off_time) >= 0:
            midi.send(pending_note_off)
            pending_note_off = None
            note_off_time = None


wait_for_connection()

print()
print("4. Sending random notes (C2 major) every second. Ctrl+C to stop.")
print("   → Bouncing line color changes with each note!")

note_counter = 0
last_note_time = time.ticks_ms()
NOTE_INTERVAL_MS = 1000  # Send note every second

try:
    while True:
        # Update animation continuously (non-blocking)
        update_animation()
        
        # Process pending Note Off (non-blocking timer check)
        process_note_off()
        
        if not midi.is_connected():
            print("   ⚠ Disconnected. Waiting for reconnection...")
            current_note_index = None  # Reset color to default
            pending_note_off = None  # Cancel any pending Note Off
            wait_for_connection()
            last_note_time = time.ticks_ms()  # Reset timer

        # Send note every second (non-blocking timer check)
        now = time.ticks_ms()
        if time.ticks_diff(now, last_note_time) >= NOTE_INTERVAL_MS:
            note = random.choice(C2_MAJOR_NOTES)
            note_counter += 1
            
            # Find the note index for color mapping
            note_index = C2_MAJOR_NOTES.index(note)
            current_note_index = note_index  # Update color for animation

            send_note_on(note)  # Non-blocking: schedules Note Off
            note_name = NOTE_NAME_LOOKUP.get(note, f"MIDI {note}")
            print(f"   → Note #{note_counter:03d}: {note_name}")
            
            last_note_time = now

        # No sleep - tight loop allows BTstack to process events
        # MicroPython's scheduler handles yielding automatically
except KeyboardInterrupt:
    print("\n   Stopped by user.")
except Exception as exc:
    print(f"\n   ✗ Runtime error: {exc}")
    import sys

    sys.print_exception(exc)
finally:
    if picounicorn:
        picounicorn.clear()
    print("=== Demo Complete ===")
    print(f"Total notes attempted: {note_counter}")

