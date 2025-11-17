#!/usr/bin/env python3
"""
Thonny-compatible upload script
Run this from Thonny's Tools > Run current script in terminal
Or use: python3 upload_thonny.py
"""

import os
import sys

try:
    import thonny
    from thonny import get_workbench
    from thonny.plugins.micropython import (
        BareMetalMicroPythonProxy,
        MicroPythonProxy,
    )
    
    # Get the connected device
    backend = get_workbench().get_backend()
    if hasattr(backend, 'proxy') and isinstance(backend.proxy, MicroPythonProxy):
        proxy = backend.proxy
        
        files_to_upload = [
            ('main.py', 'main.py'),
            ('lib/__init__.py', 'lib/__init__.py'),
            ('lib/unicorn_display.py', 'lib/unicorn_display.py'),
            ('lib/midi_tools.py', 'lib/midi_tools.py'),
        ]
        
        print("Uploading files via Thonny...")
        for local_path, remote_path in files_to_upload:
            if not os.path.exists(local_path):
                print(f"  ⚠ Skipping {local_path} (not found)")
                continue
            
            print(f"  → {local_path} → {remote_path}")
            try:
                with open(local_path, 'rb') as f:
                    proxy.put_file(local_path, remote_path)
                print(f"    ✓ Uploaded")
            except Exception as e:
                print(f"    ✗ Error: {e}")
        
        print("\n✓ Upload complete!")
    else:
        print("Error: Not connected to MicroPython device in Thonny")
        print("Please connect to your Pico W first (Tools > Options > Interpreter)")
        sys.exit(1)
        
except ImportError:
    print("This script requires Thonny. Using alternative method...")
    print("\nAlternative: Use mpremote or the upload.sh script")
    sys.exit(1)

