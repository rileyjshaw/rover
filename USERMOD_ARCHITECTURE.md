# MicroPython Usermod Architecture

This document describes how our custom modules are structured according to MicroPython best practices.

## Overview

Following the [MicroPython C modules documentation](https://docs.micropython.org/en/latest/develop/cmodules.html), we use a two-library approach:

1. **STATIC library** - For external library code (not QSTR-scanned)
2. **INTERFACE library** - For MicroPython wrapper code (QSTR-scanned)

## Why This Structure?

MicroPython's `usermod_gather_sources()` function recursively scans INTERFACE libraries for QSTR strings. External library code should NOT be QSTR-scanned because:
- It doesn't use MicroPython APIs
- It would pollute the QSTR namespace
- It can cause duplicate QSTR errors

## Module Structure

### MIDI Module (`modules/midi/`)

```
midi/
├── micropython.cmake    # Module configuration
├── midi.c               # MicroPython wrapper (QSTR-scanned)
└── ble-midi2usbhost/    # External library (not QSTR-scanned)
    └── lib/
        ├── pico-w-ble-midi-lib/
        ├── ring_buffer_lib/
        └── usb_midi_host/
```

**Libraries:**
- `midi_lib` (STATIC) - External C library sources
- `usermod_midi` (INTERFACE) - MicroPython wrapper

### Pico Unicorn Module (`modules/pico_unicorn/`)

```
pico_unicorn/
├── micropython.cmake         # Module configuration
├── pico_unicorn_wrap.cpp     # MicroPython wrapper (QSTR-scanned)
└── (pimoroni-pico library)   # External C++ library (not QSTR-scanned)
```

**Libraries:**
- `pico_unicorn_lib` (STATIC) - Pimoroni library sources
- `usermod_pico_unicorn` (INTERFACE) - MicroPython wrapper

## Key Principles

1. **Path Calculation**: Use `${CMAKE_CURRENT_LIST_DIR}` for relative paths
   ```cmake
   # From modules/midi: ../../.. gets to micropython root
   get_filename_component(MICROPYTHON_ROOT ${CMAKE_CURRENT_LIST_DIR}/../../.. ABSOLUTE)
   ```

2. **QSTR Scanning**: Only wrapper files in INTERFACE libraries are scanned
   ```cmake
   # Wrapper (QSTR-scanned)
   target_sources(usermod_midi INTERFACE ${MIDI_DIR}/midi.c)
   
   # Library (not QSTR-scanned)
   target_sources(midi_lib PRIVATE ${LIB_SOURCES})
   ```

3. **Transitive Linking**: STATIC library linked through INTERFACE library
   ```cmake
   target_link_libraries(usermod_midi INTERFACE midi_lib)
   target_link_libraries(usermod INTERFACE usermod_midi)
   ```

4. **Include Directories**: Set separately for STATIC and INTERFACE libraries
   - STATIC libraries use `PRIVATE` includes
   - INTERFACE libraries use `INTERFACE` includes

## Benefits

- ✅ Clean QSTR namespace (no library code pollution)
- ✅ Proper separation of concerns
- ✅ Follows MicroPython best practices
- ✅ Easier to maintain and debug
- ✅ Consistent with official examples

## References

- [MicroPython C Modules Documentation](https://docs.micropython.org/en/latest/develop/cmodules.html)
- [MicroPython Examples](https://github.com/micropython/micropython/tree/master/examples/usercmodule)

