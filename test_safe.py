"""
Safe test script - tests imports one at a time
Upload this via Thonny, then run commands in REPL manually
"""

# Test 1: Basic imports
print("Test 1: Basic imports...")
import machine
print("✓ machine imported")

import time
print("✓ time imported")

# Test 2: Check if pico_unicorn module exists
print("\nTest 2: Check pico_unicorn module...")
try:
    import pico_unicorn
    print("✓ pico_unicorn module imported")
    print(f"  Module attributes: {dir(pico_unicorn)}")
except Exception as e:
    print(f"✗ Failed to import pico_unicorn: {e}")
    import sys
    sys.print_exception(e)

# Test 3: Check module constants (should be safe, no init needed)
print("\nTest 3: Check module constants...")
try:
    print(f"  WIDTH: {pico_unicorn.WIDTH}")
    print(f"  HEIGHT: {pico_unicorn.HEIGHT}")
    print(f"  BUTTON_A: {pico_unicorn.BUTTON_A}")
except Exception as e:
    print(f"✗ Error accessing constants: {e}")

# Test 4: DO NOT CALL init() - that's where it hangs
print("\nTest 4: Skipping init() (known to hang)")
print("  init() will be tested separately")

print("\n=== Safe tests complete ===")
print("If you got here, the module imported successfully")
print("The hang is likely in init(), not in the import")

