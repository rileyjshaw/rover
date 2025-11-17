# Testing the Firmware

## Connecting via Serial

1. **Find the serial port:**
   ```bash
   # On macOS/Linux:
   ls /dev/tty.usbmodem* /dev/ttyACM* /dev/ttyUSB*
   
   # Common names:
   # macOS: /dev/tty.usbmodem*
   # Linux: /dev/ttyACM0 or /dev/ttyUSB0
   ```

2. **Connect using screen:**
   ```bash
   screen /dev/tty.usbmodem* 115200
   # Replace * with the actual port number
   ```

3. **To exit screen:** Press `Ctrl+A` then `K`, then `Y` to confirm

## Test Scripts

### 1. Basic Connectivity Test (Run First)

Copy and paste this into the REPL:

```python
exec(open('test_basic.py').read())
```

Or manually run:
```python
import sys
print(sys.version)
import pico_unicorn
import midi
print("Modules loaded successfully!")
```

### 2. Pico Unicorn Test

The Unicorn module should work fully. Copy and paste:

```python
import pico_unicorn
import time

# Initialize
pico_unicorn.init()

# Set a red pixel at (0,0)
pico_unicorn.set_pixel(0, 0, 255, 0, 0)
pico_unicorn.show()

# Create a rainbow pattern
for x in range(16):
    for y in range(7):
        r = (x * 16) % 256
        g = (y * 36) % 256
        b = ((x + y) * 8) % 256
        pico_unicorn.set_pixel(x, y, r, g, b)
pico_unicorn.show()

# Wait and clear
time.sleep(2)
pico_unicorn.clear()
pico_unicorn.show()
```

### 3. MIDI Test

The MIDI module will partially work (connection checking), but `init()` requires GATT profile data:

```python
import midi

# Check if module is available
print(midi)

# Check connection (works even without init)
print(midi.is_connected())  # Should return False

# Try init (will fail - needs GATT profile)
try:
    midi.init()
except NotImplementedError as e:
    print(f"Expected: {e}")
```

## Quick Test Commands

### Test Pico Unicorn (Quick)
```python
import pico_unicorn; pico_unicorn.init(); pico_unicorn.set_pixel(0, 0, 255, 0, 0); pico_unicorn.show()
```

### Test MIDI Module (Quick)
```python
import midi; print(midi); print(midi.is_connected())
```

### Check All Modules
```python
import sys; print([m for m in sys.modules.keys() if 'unicorn' in m or 'midi' in m])
```

## Expected Results

- ✅ **pico_unicorn**: Should work fully - you should see LEDs light up
- ⚠️ **midi**: Module imports, but `init()` raises `NotImplementedError` (needs GATT profile)
- ✅ **midi.is_connected()**: Works and returns `False` when not initialized
- ⚠️ **midi.send()** and **midi.receive()**: Will fail with `RuntimeError` until `init()` is implemented

## Next Steps

To fully enable MIDI:
1. Generate GATT profile data from the `.gatt` file in `ble-midi2usbhost`
2. Integrate the profile data into `midi.init()`
3. Test BLE MIDI connection with a MIDI device/app


