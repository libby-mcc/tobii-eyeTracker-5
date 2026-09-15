"""
Tobii Eye Tracker 5 -> console gaze printer, via Stream Engine.

Loads tobii_stream_engine.dll directly with ctypes. No compiler, no
packages. Verified against DLL 4.25.0.3.

RUN
    python gaze_console.py

If tobii_probe.py found your device, this should too -- it uses the
same load path and the same api/enumerate calls.

WHAT IT PRINTS
    timestamp_us, x, y, validity -- one line per sample.
    On exit (Ctrl+C) it reports the MEASURED sample rate.

WHAT TO DO WITH IT
    1. Let it run 30 seconds while looking around. Ctrl+C. Note the Hz.
    2. Fixate each screen corner in turn and note the x/y values. That
       pins down the coordinate convention empirically instead of by
       assumption.

IF IT CRASHES AT tobii_device_create
    Set USE_FIELD_OF_USE = False below. See the comment there.
"""

import ctypes
import os
import sys
from ctypes import (
    CFUNCTYPE, POINTER, Structure, byref,
    c_char_p, c_float, c_int, c_int64, c_uint32, c_void_p,
)

# --- configuration -------------------------------------------------------

# Load the DLL from its install directory rather than copying it out.
# It depends on sibling DLLs in this folder; copying it alone produces
# "WinError 126: module could not be found", which looks like the DLL
# is missing when actually a DEPENDENCY is.
TOBII_DIR = r"C:\Program Files\Tobii\Tobii EyeX"
DLL_PATH = os.path.join(TOBII_DIR, "tobii_stream_engine.dll")

# Stream Engine 4.x takes a field-of-use argument in tobii_device_create;
# older versions don't. If you get a hard crash or access violation at
# that call, set this False.
#
# Why it crashes rather than erroring: if the real signature has 3
# params, our 3rd argument (the integer 1) lands where the output
# pointer belongs, and the DLL writes a handle to memory address 1.
USE_FIELD_OF_USE = True

# --- constants (from tobii.h) --------------------------------------------

TOBII_ERROR_NO_ERROR = 0
TOBII_VALIDITY_VALID = 1

# INTERACTIVE is what a consumer ET5 is licensed for. ANALYTICAL needs a
# paid license key and will fail without one.
TOBII_FIELD_OF_USE_INTERACTIVE = 1


class TobiiGazePoint(Structure):
    _fields_ = [
        ("timestamp_us", c_int64),
        ("validity", c_uint32),
        ("position_xy", c_float * 2),
    ]


URL_RECEIVER = CFUNCTYPE(None, c_char_p, c_void_p)
GAZE_CALLBACK = CFUNCTYPE(None, POINTER(TobiiGazePoint), c_void_p)

# Module-level refs so the garbage collector can't reclaim these while
# native code still holds pointers to them.
_callbacks = []

# --- sample accounting ---------------------------------------------------

_stats = {"n": 0, "valid": 0, "first_us": None, "last_us": None,
          "unexpected": {}}


def load_dll():
    if ctypes.sizeof(c_void_p) != 8:
        sys.exit("Need 64-bit Python to load the x64 DLL.")
    if not os.path.exists(DLL_PATH):
        sys.exit(f"Not found: {DLL_PATH}\nEdit TOBII_DIR at the top.")
    os.add_dll_directory(TOBII_DIR)
    return ctypes.CDLL(DLL_PATH)


def declare(lib):
    lib.tobii_api_create.argtypes = [POINTER(c_void_p), c_void_p, c_void_p]
    lib.tobii_api_create.restype = c_int

    lib.tobii_enumerate_local_device_urls.argtypes = [
        c_void_p, URL_RECEIVER, c_void_p]
    lib.tobii_enumerate_local_device_urls.restype = c_int

    if USE_FIELD_OF_USE:
        lib.tobii_device_create.argtypes = [
            c_void_p, c_char_p, c_int, POINTER(c_void_p)]
    else:
        lib.tobii_device_create.argtypes = [
            c_void_p, c_char_p, POINTER(c_void_p)]
    lib.tobii_device_create.restype = c_int

    lib.tobii_gaze_point_subscribe.argtypes = [
        c_void_p, GAZE_CALLBACK, c_void_p]
    lib.tobii_gaze_point_subscribe.restype = c_int

    lib.tobii_wait_for_callbacks.argtypes = [c_int, POINTER(c_void_p)]
    lib.tobii_wait_for_callbacks.restype = c_int

    lib.tobii_device_process_callbacks.argtypes = [c_void_p]
    lib.tobii_device_process_callbacks.restype = c_int

    lib.tobii_gaze_point_unsubscribe.argtypes = [c_void_p]
    lib.tobii_device_destroy.argtypes = [c_void_p]
    lib.tobii_api_destroy.argtypes = [c_void_p]


def check(err, what):
    if err != TOBII_ERROR_NO_ERROR:
        sys.exit(f"{what} failed with error code {err}")


def on_gaze_impl(gaze_ptr, _user_data):
    g = gaze_ptr.contents
    _stats["n"] += 1
    if _stats["first_us"] is None:
        _stats["first_us"] = g.timestamp_us
    _stats["last_us"] = g.timestamp_us

    # Print invalid samples too, marked. A blink and a dead connection
    # both look like silence otherwise -- and the trail renderer later
    # needs to know where the gaps are.
    if g.validity == TOBII_VALIDITY_VALID:
        _stats["valid"] += 1
        x, y = g.position_xy[0], g.position_xy[1]
        print(f"{g.timestamp_us}  x={x:7.4f}  y={y:7.4f}  VALID")
    else:
        print(f"{g.timestamp_us}  {'':>25}INVALID")


def report():
    n = _stats["n"]
    print()
    print("--- measured ---")

    if n < 2 or _stats["first_us"] is None:
        print(f"Only {n} sample(s). Is the tracker calibrated?")
        return

    seconds = (_stats["last_us"] - _stats["first_us"]) / 1_000_000.0
    if seconds > 0:
        print(f"{n} samples over {seconds:.2f}s = {n / seconds:.1f} Hz")
        pct = 100.0 * _stats["valid"] / n
        print(f"{_stats['valid']} valid, {n - _stats['valid']} invalid "
              f"({pct:.1f}% tracked)")
        print()
        print("That Hz figure is your real gaze rate -- use it, not any "
              "number from a spec sheet or README.")

    if _stats["unexpected"]:
        print()
        print("wait_for_callbacks returned these non-zero codes:")
        for code, count in sorted(_stats["unexpected"].items()):
            print(f"  code {code}: {count}x")
        print("A code recurring harmlessly is almost certainly TIMED_OUT "
              "(normal when you blink or look away).")


def main():
    lib = load_dll()
    declare(lib)
    print(f"Loaded {DLL_PATH}\n")

    api = c_void_p()
    check(lib.tobii_api_create(byref(api), None, None), "tobii_api_create")

    urls = []

    @URL_RECEIVER
    def on_url(url, _user_data):
        urls.append(url.decode("utf-8"))

    _callbacks.append(on_url)
    check(lib.tobii_enumerate_local_device_urls(api, on_url, None),
          "tobii_enumerate_local_device_urls")

    if not urls:
        sys.exit("No eye tracker found. (Odd -- the probe saw one. "
                 "Is something else holding the device now?)")

    print(f"Found {len(urls)} device(s):")
    for u in urls:
        print(f"  {u}")
    print()

    device = c_void_p()
    url_bytes = urls[0].encode("utf-8")
    if USE_FIELD_OF_USE:
        err = lib.tobii_device_create(
            api, url_bytes, TOBII_FIELD_OF_USE_INTERACTIVE, byref(device))
    else:
        err = lib.tobii_device_create(api, url_bytes, byref(device))
    check(err, "tobii_device_create")

    on_gaze = GAZE_CALLBACK(on_gaze_impl)
    _callbacks.append(on_gaze)
    check(lib.tobii_gaze_point_subscribe(device, on_gaze, None),
          "tobii_gaze_point_subscribe")

    devices = (c_void_p * 1)(device)
    print("Streaming. Look around the screen. Ctrl+C to stop.\n")

    try:
        while True:
            # Blocks until data is available, then drains the queue by
            # invoking our callback once per pending sample.
            err = lib.tobii_wait_for_callbacks(1, devices)
            if err != TOBII_ERROR_NO_ERROR:
                # Don't assume which code means "timed out" -- tally them
                # and report at exit. Timeouts are normal and frequent.
                _stats["unexpected"][err] = \
                    _stats["unexpected"].get(err, 0) + 1
            check(lib.tobii_device_process_callbacks(device),
                  "tobii_device_process_callbacks")
    except KeyboardInterrupt:
        print()
    finally:
        report()
        lib.tobii_gaze_point_unsubscribe(device)
        lib.tobii_device_destroy(device)
        lib.tobii_api_destroy(api)


if __name__ == "__main__":
    main()