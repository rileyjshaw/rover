#!/bin/bash
# Build script for MicroPython Pico W firmware with BLE MIDI and Unicorn Pack support

set -e  # Exit on error

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== MicroPython Pico W Firmware Build ==="
echo ""

# Initialize/update git submodules
echo "Step 1: Initializing git submodules..."
if [ -f .gitmodules ]; then
    git submodule update --init --recursive
else
    echo "Warning: .gitmodules not found. Submodules may not be initialized."
fi

# Initialize MicroPython's submodules (tinyusb, btstack, etc.)
if [ -d "micropython" ]; then
    echo "Initializing MicroPython submodules..."
    cd micropython
    if [ -f .gitmodules ]; then
        git submodule update --init --recursive lib/tinyusb lib/btstack lib/lwip lib/pico-sdk lib/cyw43-driver lib/mbedtls
    fi
    cd "$SCRIPT_DIR"
fi

# Initialize nested submodules in ble-midi2usbhost
if [ -d "micropython/ports/rp2/modules/midi/ble-midi2usbhost" ]; then
    echo "Initializing ble-midi2usbhost submodules..."
    cd micropython/ports/rp2/modules/midi/ble-midi2usbhost
    git submodule update --init --recursive
    cd "$SCRIPT_DIR"
fi

echo ""

# Check if MicroPython directory exists
if [ ! -d "micropython" ]; then
    echo "Error: micropython directory not found!"
    echo "Please ensure MicroPython is cloned or added as a submodule."
    exit 1
fi

# Navigate to MicroPython rp2 port
cd micropython/ports/rp2

# Get absolute path to modules directory
MODULES_CMAKE="$SCRIPT_DIR/micropython/ports/rp2/modules/micropython.cmake"

echo "Step 2: Building MicroPython firmware..."
echo "Board: RPI_PICO_W"
echo "User modules: $MODULES_CMAKE"
echo ""

# Clean previous build (optional, comment out if you want incremental builds)
# make BOARD=RPI_PICO_W clean

# Build the firmware
# Set CMAKE_POLICY_VERSION_MINIMUM to work around mbedtls CMake compatibility issue
export CMAKE_POLICY_VERSION_MINIMUM=3.5
make BOARD=RPI_PICO_W USER_C_MODULES="$MODULES_CMAKE" -j$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)

# Check if build was successful
BUILD_DIR="build-RPI_PICO_W"
FIRMWARE_FILE="$BUILD_DIR/firmware.uf2"

if [ -f "$FIRMWARE_FILE" ]; then
    echo ""
    echo "=== Build Successful! ==="
    echo "Firmware location: $SCRIPT_DIR/micropython/ports/rp2/$FIRMWARE_FILE"
    echo ""
    echo "To flash to your Pico W:"
    echo "1. Hold BOOTSEL button on Pico W"
    echo "2. Connect USB cable"
    echo "3. Copy $FIRMWARE_FILE to the mounted drive"
    echo ""
    
    # Optionally copy to project root
    cp "$FIRMWARE_FILE" "$SCRIPT_DIR/firmware.uf2"
    echo "Firmware also copied to: $SCRIPT_DIR/firmware.uf2"
else
    echo ""
    echo "=== Build Failed ==="
    echo "Firmware file not found: $FIRMWARE_FILE"
    exit 1
fi

