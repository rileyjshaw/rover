"""
Minimal test for Pico Unicorn
Run this in REPL to test if the display is working
"""

from picounicorn import PicoUnicorn

# Create instance (this is where it might hang if hardware isn't connected)
print("Creating PicoUnicorn instance...")
picounicorn = PicoUnicorn()
print("✓ Instance created")

# Light up a few pixels to verify it's working
print("Setting pixels...")
picounicorn.set_pixel(0, 0, 255, 0, 0)    # Top-left: Red
picounicorn.set_pixel(15, 0, 0, 255, 0)   # Top-right: Green
picounicorn.set_pixel(0, 6, 0, 0, 255)    # Bottom-left: Blue
picounicorn.set_pixel(15, 6, 255, 255, 0) # Bottom-right: Yellow
print("✓ Pixels set - you should see 4 colored corners")

# Test button
print("Press Button A to continue...")
while not picounicorn.is_pressed(0):  # Button A = 0
    pass
print("✓ Button A pressed!")

# Clear
picounicorn.clear()
print("✓ Display cleared")

print("Test complete!")

