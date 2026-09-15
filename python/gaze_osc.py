"""
Tobii Eye Tracker 5 -> OSC broadcaster.

Same device code as gaze_console.py, but instead of printing every
sample it sends each one over OSC to a Processing sketch on localhost.

SETUP
    pip install python-osc

RUN
    python gaze_osc.py

    Start this BEFORE or AFTER the Processing sketch -- order doesn't
    matter. UDP is connectionless, so neither end needs the other to
    exist. If nothing is listening, packets are simply dropped.

MESSAGE FORMAT
    /gaze  x(float)  y(float)  valid(int 0|1)

    x and y are passed through EXACTLY as the tracker reports them --
    no clamping, no remapping, no smoothing. All interpretation happens
    in the sketch. That keeps this producer honest and means you can
    change the visual treatment without touching device code.

NOTE ON LICENSING
    This sends to 127.0.0.1 only. It does not store gaze data or send
    it off this machine, which is what the Tobii SDLA's "Interactive
    Use" definition permits. Don't change TARGET_HOST to another
    machine's address without checking that first.
"""

import ctypes
import os
import sys
import time
from ctypes import (
    CFUNCTYPE, POINTER, Structure, byref,
    c_char_p, c_float, c_int, c_int64, c_uint32, c_void_p,
)

try:
    from pythonosc.udp_client import SimpleUDPClient
except ImportError:
    sys.exit("Missing python-osc. Run:  pip install python-osc")

# --- configuration -------------------------------------------------------

TOBII_DIR = r"C:\Program Files\Tobii\Tobii EyeX"
DLL_PATH = os.path.join(TOBII_DIR, "tobii_stream_engine.dll")

TARGET_HOST = "127.0.0.1"    ##loop back address (data remains on the same machine)
TARGET_PORT = 12001         # must match oscP5 in the sketch

USE_FIELD_OF_USE = True      # set False if it crashes at device_create

PRINT_EVERY = 30             # console echo every Nth sample (0 = silent)

# --- constants -----------------------------------------------------------

TOBII_ERROR_NO_ERROR = 0
TOBII_VALIDITY_VALID = 1
TOBII_FIELD_OF_USE_INTERACTIVE = 1


class TobiiGazePoint(Structure):
    _fields_ = [
        ("timestamp_us", c_int64),
        ("validity", c_uint32),
        ("position_xy", c_float * 2),
    ]


URL_RECEIVER = CFUNCTYPE(None, c_char_p, c_void_p)
GAZE_CALLBACK = CFUNCTYPE(None, POINTER(TobiiGazePoint), c_void_p)

_callbacks = []              # keep alive against the GC
_client = None
_state = {"n": 0, "sent": 0, "t0": None}


def load_dll():
    if ctypes.sizeof(c_void_p) != 8:
        sys.exit("Need 64-bit Python.")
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
    _state["n"] += 1
    if _state["t0"] is None:
        _state["t0"] = time.time()

    valid = 1 if g.validity == TOBII_VALIDITY_VALID else 0
    x = float(g.position_xy[0])
    y = float(g.position_xy[1])

    # Send invalid samples too, flagged. The sketch needs to know where
    # the gaps are so the trail can break rather than drawing a straight
    # line through a blink -- a saccade that never happened.
    _client.send_message("/gaze", [x, y, valid])
    _state["sent"] += 1

    if PRINT_EVERY and _state["n"] % PRINT_EVERY == 0:
        tag = "VALID" if valid else "INVALID"
        print(f"\r{_state['sent']:>7} sent   "
              f"x={x:7.4f} y={y:7.4f}  {tag:<7}", end="", flush=True)


def main():
    global _client
    _client = SimpleUDPClient(TARGET_HOST, TARGET_PORT)

    lib = load_dll()
    declare(lib)

    api = c_void_p()
    check(lib.tobii_api_create(byref(api), None, None), "tobii_api_create")

    urls = []

    @URL_RECEIVER
    def on_url(url, _user):
        urls.append(url.decode("utf-8"))

    _callbacks.append(on_url)
    check(lib.tobii_enumerate_local_device_urls(api, on_url, None),
          "tobii_enumerate_local_device_urls")
    if not urls:
        sys.exit("No eye tracker found.")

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
    print(f"Device: {urls[0]}")
    print(f"Sending /gaze to {TARGET_HOST}:{TARGET_PORT}")
    print("Ctrl+C to stop.\n")

    try:
        while True:
            lib.tobii_wait_for_callbacks(1, devices)
            check(lib.tobii_device_process_callbacks(device),
                  "tobii_device_process_callbacks")
    except KeyboardInterrupt:
        print("\n")
    finally:
        if _state["t0"]:
            secs = time.time() - _state["t0"]
            print(f"{_state['sent']} messages over {secs:.1f}s "
                  f"= {_state['sent'] / secs:.1f} Hz")
        lib.tobii_gaze_point_unsubscribe(device)
        lib.tobii_device_destroy(device)
        lib.tobii_api_destroy(api)


if __name__ == "__main__":
    main()