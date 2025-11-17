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
    """Wait for MIDI connection while animation runs."""
    if not picounicorn:
        print("3. Waiting for MIDI connection (no display available)...")
    else:
        print("3. Waiting for MIDI connection (bouncing line animation running)...")
    
    while not midi.is_connected():
        update_animation()  # Keep animation running while waiting
        time.sleep(0.01)
    
    print("   ✓ Connected!")


def send_note(note):
    """Send a single note with explicit Note On/Off messages."""
    note_on = bytes([0x90, note, 0x64])
    note_off = bytes([0x80, note, 0x40])
    midi.send(note_on)
    time.sleep(0.1)
    midi.send(note_off)


wait_for_connection()

print()
print("4. Sending random notes (C2 major) every second. Ctrl+C to stop.")
print("   → Bouncing line color changes with each note!")

note_counter = 0
last_note_time = time.ticks_ms()
NOTE_INTERVAL_MS = 1000  # Send note every second

try:
    while True:
        # Update animation continuously
        update_animation()
        
        if not midi.is_connected():
            print("   ⚠ Disconnected. Waiting for reconnection...")
            current_note_index = None  # Reset color to default
            wait_for_connection()
            last_note_time = time.ticks_ms()  # Reset timer

        # Send note every second
        now = time.ticks_ms()
        if time.ticks_diff(now, last_note_time) >= NOTE_INTERVAL_MS:
            note = random.choice(C2_MAJOR_NOTES)
            note_counter += 1
            
            # Find the note index for color mapping
            note_index = C2_MAJOR_NOTES.index(note)
            current_note_index = note_index  # Update color for animation

            send_note(note)
            note_name = NOTE_NAME_LOOKUP.get(note, f"MIDI {note}")
            print(f"   → Note #{note_counter:03d}: {note_name}")
            
            last_note_time = now

        time.sleep(0.01)  # Small sleep to allow BTstack to run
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

