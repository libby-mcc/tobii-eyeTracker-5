# TOBII EYE TRACKER 5
*Stream Tobii Eye Tracker 5 gaze data into Processing (Java) or p5.js using Python and OSC.<br>
By Elizabeth McCaffrey, September 2026*

## Overview
These scripts read live gaze data from a Tobii Eye Tracker 5 through Tobii's built-in Stream Engine (the `tobii_stream_engine.dll` that comes with Tobii Experience). Python sends that data over OSC, and a sketch receives it and draws with it.

```
Tobii Eye Tracker 5
      │  (Stream Engine DLL)
      ▼
python/gaze_osc.py ── OSC /gaze ──► Processing sketch       (processing/eyeTracker_osc)
                   │
                   └─ OSC /gaze ──► python/osc_to_websocket.py ── WebSocket ──► p5.js sketch  (p5js)
```

Browsers can't receive OSC directly, so the p5.js version needs one extra script (`osc_to_websocket.py`) to pass the data along.

Both example sketches show your webcam full screen, place a red crosshair where you're looking, and draw a black line along your gaze path. Use them as a starting point for your own work.

## Requirements
| | |
| --- | --- |
| **Hardware** | Tobii Eye Tracker 5, mounted on your monitor and plugged in over USB |
| **OS** | Windows 10/11 (Tobii Experience and the Stream Engine DLL are Windows-only) |
| **Tobii software** | Tobii Experience, installed and calibrated (see below) |
| **Python** | Python 3.8 or newer, **64-bit** ([python.org](https://www.python.org/downloads/)). During install, tick **"Add python.exe to PATH"** |
| **Python packages** | `python-osc` (all workflows), `websockets` (p5.js only) |
| **Processing route** | [Processing 4](https://processing.org/download) with the **oscP5** and **Video Library for Processing 4** libraries |
| **p5.js route** | A modern browser (Chrome recommended) and a way to serve the files locally (see the p5.js section) |
| **Webcam** | Optional. The example sketches draw over a webcam feed |

## 1. Set up the Tobii Eye Tracker 5
The Tobii Eye Tracker 5 is a device for eye and head tracking. It's built for video games, but it also works for other visual and interactive projects. This repo tries to make those uses easy to get started with.

1. **Plug in the tracker.** Windows should download the drivers and **Tobii Experience** automatically. Give it at least 5 minutes; it should open by itself when it's done. If it doesn't, install it from the [official Tobii page](https://gaming.tobii.com/getstarted/).
2. **Calibrate.** In Tobii Experience, follow the on-screen setup. Then click the **gear icon → Improve calibration**. Sit where you'll be sitting while you use the sketches.
3. **Re-calibrate when you move.** If you change your seat, monitor or viewing distance a lot, run the calibration again. Inaccurate gaze is almost always a calibration problem.
4. **Close other eye-tracking apps** (Tobii Ghost, games, Talon and so on) that might be using the device.

### Licensing: please read
The Tobii Eye Tracker 5 is licensed for **interactive use only**: you may use it as live input, but you may **not** store eye-tracking data or send it to another device or network. From the [Tobii end-user license agreement](https://gaming.tobii.com/tobii-eye-tracking-end-user-license-use-agreement/):

> *1.1 You are hereby granted a license to use Tobii Eye Tracking solely for your own use, which includes Interactive Use. "Interactive Use" is the use of Eye Tracking Data as a user input for interactive experiences in games or other software, excluding the right to store Eye Tracking Data, or transfer Eye Tracking Data to another computing device or network. "Eye Tracking Data" is data about a user's eye gaze, pupil size, facial expression, behaviour, presence, head pose or position from Tobii Eye Tracking, in raw or processed form, on its own or in combination with other information.*

That's why every script here sends data only to `127.0.0.1` (this computer). **Don't change the hosts to another machine's address, and don't log gaze data to files.** Follow the license terms whenever you use the device.

## 2. Set up Python
Open a terminal (PowerShell or Command Prompt) and install the packages:

```bash
pip install python-osc websockets
```

(`websockets` is only needed for p5.js, but it doesn't hurt to have it.)

Check that your Python is 64-bit; the scripts will also tell you if it isn't:
```bash
python -c "import struct; print(struct.calcsize('P') * 8, 'bit')"
```

Then `cd` into the `python` folder of this repo, then run the two check scripts in order:

```bash
cd path/to/tobii-eyeTracker-5/python

python tobii_probe.py      # 1. checks that the DLL loads and the tracker is found
python gaze_console.py     # 2. prints live gaze samples; Ctrl+C to stop
```

- `tobii_probe.py` should end with `Device found. Run gaze_console.py next.`
- `gaze_console.py` should print a line per sample, like `x= 0.5123  y= 0.4870  VALID`. Look at each corner of the screen: top-left should be close to `(0, 0)` and bottom-right close to `(1, 1)`. When you press Ctrl+C it reports the real sample rate.

When both of these work, choose **Processing** or **p5.js** below.

## 3a. Processing (Java)
**One-time setup:** in Processing, go to **Sketch → Import Library… → Manage Libraries**, then search for and install:
- **oscP5** (receives OSC)
- **Video Library for Processing 4** (the webcam feed)

**Run it:**
1. In a terminal in the `python` folder, start the sender:
   ```bash
   python gaze_osc.py
   ```
   It prints `Sending /gaze to 127.0.0.1:12001` and a running count of samples sent.
2. In Processing, open `processing/eyeTracker_osc/eyeTracker_osc.pde` and press **Run**.

The sketch opens full screen. Press **Esc** to quit, then press **Ctrl+C** in the terminal to stop Python. You can start them in either order.

**Notes**
- No webcam, or the wrong one? Change `CAMPORT` at the top of the sketch. Processing lists the cameras it finds in the console.
- `PORT` in the sketch must match `TARGET_PORT` in `gaze_osc.py` (default `12001`).
- The sketch uses `fullScreen()` because gaze coordinates are relative to the whole monitor. If you switch to `size(...)`, the crosshair will no longer line up with where you're looking.

## 3b. p5.js
Browsers can't receive OSC, so p5.js needs `osc_to_websocket.py` running in between. It receives the OSC messages and forwards them to the browser over a WebSocket.

**Run it:**
1. **Terminal 1:** start the sender:
   ```bash
   python gaze_osc.py
   ```
2. **Terminal 2:** start the bridge:
   ```bash
   python osc_to_websocket.py
   ```
   It prints `Serving WebSocket on ws://127.0.0.1:8081`, then `browser connected` once the sketch connects.
3. **Terminal 3:** serve the sketch folder and open it in a browser:
   ```bash
   cd path/to/tobii-eyeTracker-5/p5js
   python -m http.server 8000
   ```
   Then go to **http://localhost:8000** in Chrome.
   (VS Code's **Live Server** extension also works: right-click `index.html` → *Open with Live Server*.)
4. **Allow camera access** when the browser asks, then press **F** to go full screen.

**Keys:** `F` toggles full screen, `C` clears the trail.

**Notes**
- **Run the bridge _or_ the Processing sketch, not both.** They both listen on OSC port 12001, and only one program can use it at a time.
- **Full screen matters.** Tobii reports gaze relative to the whole monitor, so the crosshair only lines up when the canvas covers the whole screen. Browsers only allow full screen after a key press or click, which is why it's on the **F** key.
- **Why a local server instead of double-clicking `index.html`?** Browsers often block the webcam on `file://` pages. `localhost` is treated as secure, so the camera works.
- **p5.js Web Editor:** you can paste `sketch.js` into [editor.p5js.org](https://editor.p5js.org) instead. Chrome usually allows an https page to connect to `ws://127.0.0.1`, but some browsers (such as Safari) block it. If it won't connect, use the local server.
- Gaze data still never leaves your computer: the WebSocket listens only on `127.0.0.1`.
- `WS_URL` in `sketch.js` must match `WS_PORT` in `osc_to_websocket.py` (default `8081`).

## Scripts
| Script | What it does |
| --- | --- |
| [tobii_probe.py](python/tobii_probe.py) | **Run first.** Checks that the Tobii DLL loads, that it has the functions the scripts need, and that the tracker is found. |
| [gaze_console.py](python/gaze_console.py) | Prints live gaze samples to the console and reports the real sample rate when you quit. Good for debugging and checking accuracy. |
| [gaze_osc.py](python/gaze_osc.py) | **The sender.** Streams gaze data as OSC to `127.0.0.1:12001`. Needed for both Processing and p5.js. |
| [osc_to_websocket.py](python/osc_to_websocket.py) | **p5.js only.** Receives OSC on port 12001 and forwards it to the browser as JSON on `ws://127.0.0.1:8081`. |
| [eyeTracker_osc.pde](processing/eyeTracker_osc/eyeTracker_osc.pde) | **Processing receiver.** Webcam background, red gaze crosshair and black gaze trail. |
| [sketch.js](p5js/sketch.js) + [index.html](p5js/index.html) | **p5.js receiver.** The same sketch, ported to p5.js. |

## Data format
Each gaze sample is sent as:

| Field | Type | Meaning |
| --- | --- | --- |
| `x` | float | Horizontal gaze position, normalized to the screen: `0` = left edge, `1` = right edge |
| `y` | float | Vertical gaze position, normalized to the screen: `0` = top edge, `1` = bottom edge |
| `valid` | int | `1` = the tracker sees your eyes; `0` = blink, looking away or lost tracking (ignore `x`/`y`) |

- **OSC (Processing):** address `/gaze`, arguments `x, y, valid`
- **WebSocket (p5.js):** JSON text, e.g. `{"x": 0.512, "y": 0.487, "valid": 1}`

Values are passed through exactly as the tracker reports them: no smoothing or clamping. Gaze can go slightly outside `0–1` if you look past the edge of the screen. To get pixels, multiply by the canvas size (`map(x, 0, 1, 0, width)`).

The sample rate is set by the device, not by the sketch. Run `gaze_console.py` and press Ctrl+C to measure yours.

Both sketches ignore gaze for `RECOVERY_MS` (120 ms) after an invalid sample. This hides the jumpy samples that come right after a blink.

## Making it your own
In both sketches, the main things to change are:
- **`drawTrail()`**: how the gaze path is drawn (color, thickness, fading, particles and so on).
- **The crosshair** in `draw()`: what marks the current gaze point.
- **The webcam background:** remove the `image(cam, ...)` line for a plain canvas.
- **`trail`:** in p5.js, `MAX_TRAIL` limits how many points are kept so long sessions don't slow down. In Processing, the trail keeps growing until you restart the sketch.

## Troubleshooting
| Problem | Fix |
| --- | --- |
| `Not found: C:\Program Files\Tobii\Tobii EyeX\tobii_stream_engine.dll` | Tobii Experience isn't installed or is installed somewhere else. Find `tobii_stream_engine.dll` on your computer and change `TOBII_DIR` at the top of each Python script. |
| `Need 64-bit Python` | Install 64-bit Python from python.org. |
| `WinError 126` when loading the DLL | A file the DLL depends on is missing. Load the DLL from its install folder (don't copy it elsewhere) and reinstall Tobii Experience if needed. |
| `No eye tracker found` / `No devices found` | Check that the tracker is plugged in and Tobii Experience is running, and close other apps that use it (Tobii Ghost, games, Talon). |
| Python crashes at `tobii_device_create` | Set `USE_FIELD_OF_USE = False` near the top of `gaze_console.py` / `gaze_osc.py`. |
| `Missing python-osc` / `Missing websockets` | `pip install python-osc websockets` |
| Gaze is offset or jittery | Re-calibrate in Tobii Experience (gear icon → Improve calibration), and make sure the sketch is full screen. |
| Processing sketch runs but the crosshair doesn't move | Is `gaze_osc.py` running and counting up? Do the ports match (`12001`)? Is `osc_to_websocket.py` also running? Stop it, since it uses the same port. |
| Processing: `cam connection failed` or a camera error on start | Change `CAMPORT`, or check that another app isn't using the webcam. |
| `osc_to_websocket.py`: *Could not listen for OSC on port 12001* | Something else (usually the Processing sketch) is using the port. Close it. |
| p5.js says *not connected* | Start `osc_to_websocket.py`. The sketch reconnects every second on its own. |
| p5.js: *connected – waiting for valid gaze* | The bridge is up but isn't getting data. Start `gaze_osc.py` and look at the screen. |
| p5.js: no webcam | Open the sketch through `http://localhost` (not `file://`) and allow camera access. |
| `pip` or `python` not recognized | Python isn't on your PATH. Reinstall with **"Add python.exe to PATH"** ticked, or try `py` instead of `python`. |
