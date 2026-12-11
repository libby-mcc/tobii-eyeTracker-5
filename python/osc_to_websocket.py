"""
OSC -> WebSocket bridge, for p5.js (or any browser sketch).

Browsers cannot receive OSC/UDP directly, so this script listens for the
/gaze messages that gaze_osc.py sends and forwards each one to every
connected browser over a WebSocket, as JSON.

    gaze_osc.py  --OSC/UDP :12001-->  osc_to_websocket.py  --WS :8081-->  p5.js

SETUP
    pip install python-osc websockets

RUN (two terminals)
    python gaze_osc.py
    python osc_to_websocket.py

    Then open the p5.js sketch. Start order doesn't matter: the sketch
    keeps retrying until the bridge is up.

    NOTE: this bridge listens on the same OSC port as the Processing
    sketch (12001), so run either this bridge OR the Processing sketch,
    not both at once.

MESSAGE FORMAT (sent to the browser)
    {"x": float, "y": float, "valid": 0|1}

    Values are passed through exactly as gaze_osc.py sends them.

NOTE ON LICENSING
    Both the OSC listener and the WebSocket server are bound to
    127.0.0.1, so gaze data never leaves this machine. Don't change the
    hosts to 0.0.0.0 or another address without checking the Tobii
    license terms first.
"""

import asyncio
import json
import sys

try:
    from pythonosc.dispatcher import Dispatcher
    from pythonosc.osc_server import AsyncIOOSCUDPServer
except ImportError:
    sys.exit("Missing python-osc. Run:  pip install python-osc")

try:
    import websockets
except ImportError:
    sys.exit("Missing websockets. Run:  pip install websockets")

# --- configuration -------------------------------------------------------

OSC_HOST = "127.0.0.1"
OSC_PORT = 12001        # must match TARGET_PORT in gaze_osc.py

WS_HOST = "127.0.0.1"
WS_PORT = 8081          # must match WS_URL in the p5.js sketch

PRINT_EVERY = 30        # console echo every Nth message (0 = silent)

# --- bridge --------------------------------------------------------------

_clients = set()
_state = {"n": 0}


def on_gaze(_address, *args):
    if len(args) < 3:
        return
    x, y, valid = float(args[0]), float(args[1]), int(args[2])
    msg = json.dumps({"x": x, "y": y, "valid": valid})

    # broadcast() never blocks: a slow browser tab skips messages instead
    # of making the whole bridge fall behind.
    websockets.broadcast(_clients, msg)

    _state["n"] += 1
    if PRINT_EVERY and _state["n"] % PRINT_EVERY == 0:
        tag = "VALID" if valid else "INVALID"
        print(f"\r{_state['n']:>7} forwarded to {len(_clients)} client(s)   "
              f"x={x:7.4f} y={y:7.4f}  {tag:<7}", end="", flush=True)


async def ws_handler(websocket, *_):
    _clients.add(websocket)
    print(f"\nbrowser connected    ({len(_clients)} total)")
    try:
        await websocket.wait_closed()
    finally:
        _clients.discard(websocket)
        print(f"\nbrowser disconnected ({len(_clients)} total)")


async def main():
    dispatcher = Dispatcher()
    dispatcher.map("/gaze", on_gaze)

    loop = asyncio.get_running_loop()
    try:
        server = AsyncIOOSCUDPServer((OSC_HOST, OSC_PORT), dispatcher, loop)
        transport, _ = await server.create_serve_endpoint()
    except OSError as e:
        sys.exit(f"Could not listen for OSC on port {OSC_PORT}: {e}\n"
                 "Is the Processing sketch (or another bridge) already "
                 "running? Close it and try again.")

    try:
        async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
            print(f"Listening for /gaze OSC on {OSC_HOST}:{OSC_PORT}")
            print(f"Serving WebSocket on ws://{WS_HOST}:{WS_PORT}")
            print("Ctrl+C to stop.\n")
            await asyncio.Future()  # run forever
    finally:
        transport.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nbridge stopped")
