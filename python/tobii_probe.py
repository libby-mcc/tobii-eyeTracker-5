"""
Tobii Stream Engine probe. Does the minimum needed to answer:
  1. Does the DLL load (and can it find its dependencies)?
  2. Which of the functions we need does it actually export?
  3. Does it see your eye tracker?

Run this BEFORE gaze_console.py. It fails fast and tells you where.

    python tobii_probe.py
"""

import ctypes
import os
import sys
from ctypes import CFUNCTYPE, POINTER, byref, c_char_p, c_int, c_void_p

# Load from the Tobii install directory rather than copying the DLL.
# tobii_stream_engine.dll may depend on sibling DLLs in that folder;
# copying it alone gives "WinError 126: module could not be found",
# which misleadingly looks like the DLL itself is missing.
TOBII_DIR = r"C:\Program Files\Tobii\Tobii EyeX"
DLL_NAME = "tobii_stream_engine.dll"

NEEDED = [
    "tobii_api_create",
    "tobii_api_destroy",
    "tobii_enumerate_local_device_urls",
    "tobii_device_create",
    "tobii_device_destroy",
    "tobii_gaze_point_subscribe",
    "tobii_gaze_point_unsubscribe",
    "tobii_wait_for_callbacks",
    "tobii_device_process_callbacks",
]


def step(n, msg):
    print(f"\n[{n}] {msg}")


def main():
    print(f"Python: {sys.version.split()[0]}  "
          f"{ctypes.sizeof(c_void_p) * 8}-bit")
    if ctypes.sizeof(c_void_p) != 8:
        sys.exit("FAIL: need 64-bit Python to load the x64 DLL.")

    # --- 1. load ---------------------------------------------------------
    step(1, "Loading DLL")
    dll_path = os.path.join(TOBII_DIR, DLL_NAME)
    if not os.path.exists(dll_path):
        sys.exit(f"FAIL: {dll_path} not found. Edit TOBII_DIR above.")

    try:
        os.add_dll_directory(TOBII_DIR)   # lets it find sibling deps
        lib = ctypes.CDLL(dll_path)
    except OSError as e:
        sys.exit(f"FAIL: could not load DLL.\n  {e}\n"
                 "WinError 126 usually means a DEPENDENCY is missing, "
                 "not this DLL.")
    print(f"  OK: {dll_path}")

    # --- 2. exports ------------------------------------------------------
    step(2, "Checking exported functions")
    missing = []
    for name in NEEDED:
        try:
            getattr(lib, name)
            print(f"  ok      {name}")
        except AttributeError:
            missing.append(name)
            print(f"  MISSING {name}")
    if missing:
        sys.exit(f"\nFAIL: {len(missing)} function(s) missing. This DLL has "
                 "a different API surface than expected.")

    # --- 3. api context --------------------------------------------------
    step(3, "Creating API context")
    lib.tobii_api_create.argtypes = [POINTER(c_void_p), c_void_p, c_void_p]
    lib.tobii_api_create.restype = c_int

    api = c_void_p()
    err = lib.tobii_api_create(byref(api), None, None)
    if err != 0:
        sys.exit(f"FAIL: tobii_api_create returned {err}\n"
                 "If this is an argument-count problem it may crash rather "
                 "than return; a clean nonzero code means the call shape is "
                 "right but something else failed.")
    print(f"  OK: context = {api.value:#x}")

    # --- 4. enumerate ----------------------------------------------------
    step(4, "Enumerating devices")
    URL_RECEIVER = CFUNCTYPE(None, c_char_p, c_void_p)
    lib.tobii_enumerate_local_device_urls.argtypes = [
        c_void_p, URL_RECEIVER, c_void_p]
    lib.tobii_enumerate_local_device_urls.restype = c_int

    urls = []

    @URL_RECEIVER
    def on_url(url, _user):
        urls.append(url.decode("utf-8"))

    err = lib.tobii_enumerate_local_device_urls(api, on_url, None)
    if err != 0:
        print(f"  enumerate returned error {err}")
    elif not urls:
        print("  No devices found.")
        print("  Tobii Experience running? Tracker plugged in? "
              "Anything else holding it (Ghost, a game, Talon)?")
    else:
        print(f"  OK: {len(urls)} device(s)")
        for u in urls:
            print(f"    {u}")

    lib.tobii_api_destroy.argtypes = [c_void_p]
    lib.tobii_api_destroy(api)

    print("\n--- probe complete ---")
    if urls:
        print("Device found. Run gaze_console.py next.")


if __name__ == "__main__":
    main()