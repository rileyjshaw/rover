# Uploading Files to Pico W

This project uses multiple Python files organized in a library structure. Here are several ways to upload them:

## Quick Start: Using mpremote (Recommended)

**Install mpremote:**
```bash
python3 -m pip install mpremote
```

**Run the upload script:**
```bash
./upload.sh
```

This will automatically:
- Find your connected Pico W
- Upload `main.py` to the root
- Upload all files in `lib/` to `/lib/` on the device

## Manual mpremote Upload

If you prefer to upload manually:

```bash
# Find your device
ls /dev/cu.usbmodem*

# Upload files
mpremote connect /dev/cu.usbmodem* cp main.py :main.py
mpremote connect /dev/cu.usbmodem* mkdir lib
mpremote connect /dev/cu.usbmodem* cp lib/__init__.py :lib/__init__.py
mpremote connect /dev/cu.usbmodem* cp lib/unicorn_display.py :lib/unicorn_display.py
mpremote connect /dev/cu.usbmodem* cp lib/midi_tools.py :lib/midi_tools.py
```

## Using Thonny

1. **Connect to your Pico W:**
   - Tools > Options > Interpreter
   - Select "MicroPython (Raspberry Pi Pico)"
   - Select the correct port (e.g., `/dev/cu.usbmodem*`)

2. **Open the file manager:**
   - View > Files (or press F5)

3. **Upload files:**
   - In the left panel (your computer), navigate to your project directory
   - Right-click `main.py` → "Upload to /"
   - Right-click `lib/` folder → "Upload to /" (this will upload the entire folder)

   Or upload individually:
   - `lib/__init__.py` → Upload to `/lib/`
   - `lib/unicorn_display.py` → Upload to `/lib/`
   - `lib/midi_tools.py` → Upload to `/lib/`

4. **Run your code:**
   - In the REPL, type: `import main`

## File Structure on Device

After uploading, your Pico W should have:

```
/
├── main.py
└── lib/
    ├── __init__.py
    ├── unicorn_display.py
    └── midi_tools.py
```

## Troubleshooting

### "Device not found"
- Make sure the Pico W is connected via USB
- Check that it's in MicroPython mode (not BOOTSEL mode)
- Try unplugging and replugging the USB cable

### "Permission denied"
- On macOS/Linux, you may need to add your user to the dialout group
- Or use `sudo` (not recommended)

### "ImportError: no module named 'lib'"
- Make sure you uploaded the `lib/` folder, not just individual files
- Check that `lib/__init__.py` exists on the device

### Files not appearing in Thonny
- Refresh the file manager (right-click → Refresh)
- Make sure you're looking at the device files (right panel), not your computer files (left panel)

## Alternative: Using rshell

If you prefer `rshell`:

```bash
pip install rshell
rshell -p /dev/cu.usbmodem* cp main.py /pyboard/
rshell -p /dev/cu.usbmodem* cp -r lib /pyboard/
```

