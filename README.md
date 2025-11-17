# MicroPython Pico W Firmware with BLE MIDI and Unicorn Pack

Custom MicroPython firmware for Raspberry Pi Pico W that provides:

-   **BLE MIDI** (as controller)
-   **USB MIDI** (as device/controller)
-   **Optional USB MIDI host mode**
-   **Full support for Pimoroni Pico Unicorn Pack**
-   **Python application logic** - write your code in Python!

## Project Structure

```
pi-pico-dev-round-2/
├── micropython/              # MicroPython source (git submodule)
│   └── ports/rp2/
│       └── modules/          # Custom modules
│           ├── micropython.cmake
│           ├── midi/        # BLE/USB MIDI module
│           └── pico_unicorn/ # Unicorn Pack module
├── pimoroni-pico/            # Pimoroni libraries (git submodule)
├── .gitmodules              # Git submodule definitions
├── build.sh                 # Build script
└── README.md
```

## Prerequisites

-   **ARM GCC toolchain** (`arm-none-eabi-gcc`)
-   **CMake** (3.13 or later)
-   **Make**
-   **Python 3** (for MicroPython build tools)
-   **Pico SDK** (will be fetched by MicroPython build system)

## Setup

1. **Clone this repository:**

    ```bash
    git clone <your-repo-url> pi-pico-dev-round-2
    cd pi-pico-dev-round-2
    ```

2. **Initialize git submodules:**

    ```bash
    git submodule update --init --recursive
    ```

    This will clone:

    - MicroPython source
    - Pimoroni Pico libraries
    - BLE MIDI library (rppicomidi/ble-midi2usbhost)

## Building

Run the build script:

```bash
./build.sh
```

The script will:

1. Initialize/update git submodules
2. Build MicroPython firmware with custom modules
3. Output `firmware.uf2` in `micropython/ports/rp2/build-RPI_PICO_W/`
4. Copy firmware to project root as `firmware.uf2`

### Manual Build

If you prefer to build manually:

```bash
cd micropython/ports/rp2
make BOARD=RPI_PICO_W USER_C_MODULES=modules/micropython.cmake -j
```

## Flashing Firmware

1. Hold the **BOOTSEL** button on your Pico W
2. Connect USB cable
3. Release BOOTSEL button
4. Copy `firmware.uf2` to the mounted drive
5. The Pico W will automatically reboot with the new firmware

## Uploading Python Files

After flashing firmware, you need to upload your Python application files. The project now uses a library structure:

```
pi-pico-dev-round-2/
├── main.py              # Main application
└── lib/
    ├── __init__.py
    ├── unicorn_display.py
    └── midi_tools.py
```

### Option 1: Using mpremote (Recommended)

1. **Install mpremote:**

    ```bash
    python3 -m pip install mpremote
    ```

2. **Run the upload script:**

    ```bash
    ./upload.sh
    ```

    Or manually:

    ```bash
    mpremote connect /dev/cu.usbmodem* cp main.py :main.py
    mpremote connect /dev/cu.usbmodem* cp lib/__init__.py :lib/__init__.py
    mpremote connect /dev/cu.usbmodem* cp lib/unicorn_display.py :lib/unicorn_display.py
    mpremote connect /dev/cu.usbmodem* cp lib/midi_tools.py :lib/midi_tools.py
    ```

### Option 2: Using Thonny

1. **Connect to Pico W** in Thonny (Tools > Options > Interpreter > MicroPython (Raspberry Pi Pico))
2. **Open the file manager** (View > Files)
3. **Upload files one by one:**
    - Right-click `main.py` → Upload to `/`
    - Right-click `lib/__init__.py` → Upload to `/lib/`
    - Right-click `lib/unicorn_display.py` → Upload to `/lib/`
    - Right-click `lib/midi_tools.py` → Upload to `/lib/`

### Option 3: Manual File Copy

If the Pico W appears as a mounted drive (BOOTSEL mode), you can copy files directly, but this requires the device to be in BOOTSEL mode, not MicroPython mode.

**Note:** After uploading, run `import main` in the REPL to start your application.

## Usage

### MIDI Module

```python
import midi

# Initialize MIDI
midi.init()

# Check if BLE MIDI is connected
if midi.is_connected():
    # Send MIDI message (Note On: C4, velocity 127)
    midi.send(bytes([0x90, 60, 127]))

    # Receive MIDI data
    data = midi.receive()
    if data:
        print("Received:", data)
```

### Pico Unicorn Module

```python
import pico_unicorn

# Initialize display
pico_unicorn.init()

# Set pixel at (x, y) with RGB color
pico_unicorn.set_pixel(0, 0, 255, 0, 0)  # Red pixel at top-left

# Update display
pico_unicorn.show()

# Clear display
pico_unicorn.clear()
```

### Combined Example

```python
import midi
import pico_unicorn
import time

# Initialize both
midi.init()
pico_unicorn.init()

# Main loop
while True:
    # Check for MIDI input
    if midi.is_connected():
        data = midi.receive()
        if data:
            # Light up Unicorn based on MIDI note
            note = data[1] if len(data) > 1 else 0
            x = note % 16
            y = (note // 16) % 7
            pico_unicorn.set_pixel(x, y, 255, 0, 255)
            pico_unicorn.show()

    time.sleep(0.01)
```

## Module APIs

### MIDI Module

-   `midi.init()` - Initialize BLE and USB MIDI
-   `midi.send(data)` - Send MIDI bytes (bytes object)
-   `midi.is_connected()` - Returns True if BLE MIDI is connected
-   `midi.receive()` - Receive MIDI data (returns bytes or None)

### Pico Unicorn Module

-   `pico_unicorn.init()` - Initialize the display
-   `pico_unicorn.set_pixel(x, y, r, g, b)` - Set pixel color (0-15, 0-6, 0-255)
-   `pico_unicorn.show()` - Update display with current pixel data
-   `pico_unicorn.clear()` - Clear all pixels

## Technical Details

### Libraries Used

-   **BLE MIDI**: [rppicomidi/ble-midi2usbhost](https://github.com/rppicomidi/ble-midi2usbhost)
-   **Unicorn Pack**: [pimoroni/pimoroni-pico](https://github.com/pimoroni/pimoroni-pico)

### Build System

The firmware is built using MicroPython's standard build system with `USER_C_MODULES` pointing to custom CMake configuration files. Both modules are compiled as C/C++ extensions and linked into the MicroPython firmware.

## Troubleshooting

### Build Errors

-   **Submodule not found**: Run `git submodule update --init --recursive`
-   **Missing toolchain**: Install ARM GCC: `sudo apt-get install gcc-arm-none-eabi` (Linux) or use Homebrew on macOS
-   **CMake errors**: Ensure CMake 3.13+ is installed

### Runtime Errors

-   **ImportError**: Module not compiled into firmware - check build output
-   **MIDI not working**: Ensure Pico W (not regular Pico) is used for BLE support
-   **Unicorn not working**: Check hardware connections and initialization order

## License

This project integrates code from:

-   MicroPython (MIT)
-   Pimoroni Pico libraries (MIT)
-   rppicomidi/ble-midi2usbhost (check original license)

## Contributing

Contributions welcome! Please ensure:

-   Code follows MicroPython C module conventions
-   CMake files are properly formatted
-   Build script works on Linux/macOS

## References

-   [MicroPython Documentation](https://docs.micropython.org/)
-   [MicroPython C Modules Guide](https://docs.micropython.org/en/latest/develop/cmodules.html)
-   [Pimoroni Pico Documentation](https://github.com/pimoroni/pimoroni-pico)
