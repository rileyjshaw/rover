# Testing MIDI Module

## Quick Test (if init doesn't hang)

After uploading firmware, connect via Thonny or `screen` and run:

```python
import midi
midi.init()
midi.is_connected()  # Should return False initially
```

## Diagnostic Test (if init hangs)

1. Upload `test_midi_diagnostic.py` to the Pico W
2. Run it in REPL or via Thonny
3. It will test each function individually and report where it hangs

## Step-by-Step Test (manual debugging)

1. Upload `test_midi_step_by_step.py` to the Pico W
2. Copy and paste each section one at a time into REPL
3. If it hangs at STEP 3, the issue is in `midi.init()`

## What to Check

- **If import hangs**: Issue in module registration
- **If init() hangs**: Issue in `ble_midi_server_init()` - likely:
  - `l2cap_init()` / `sm_init()` / `att_server_init()` conflict with MicroPython
  - `hci_power_control()` blocking
- **If init() works but send/receive hang**: Issue in MIDI service registration

## Current Status

The latest firmware ensures MicroPython's BTstack is initialized before calling `ble_midi_server_init()`. However, `ble_midi_server_init()` still re-initializes BTstack components which may cause conflicts.

If init() hangs, we'll need to create a custom initialization that:
1. Skips `l2cap_init()`, `sm_init()`, `att_server_init()` (already done by MicroPython)
2. Only registers the MIDI service and SM handlers
3. Skips `hci_power_control()` (already powered on)

