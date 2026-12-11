// Tobii Eye Tracker 5 -> p5.js
// Adapted from processing/eyeTracker_osc/eyeTracker_osc.pde
//
// Run, in two terminals:
//   python gaze_osc.py
//   python osc_to_websocket.py
// then open this sketch in the browser and press F for fullscreen.
//
// Browsers can't receive OSC/UDP, so osc_to_websocket.py forwards each
// /gaze message here over a WebSocket as JSON: {"x", "y", "valid"}.

// data streaming
const WS_URL = "ws://127.0.0.1:8081"; // must match WS_PORT in osc_to_websocket.py
let socket;
let connected = false;

// web cam
let cam;

// eye coords 0 -> 1
let eyeX = 0.5;
let eyeY = 0.5;
let valid = false; // gaze validity
let recovery = 0;
const RECOVERY_MS = 120;

// screen coords 0 -> width or height
let screenPosX;
let screenPosY;

let trail = []; // trail data
const MAX_TRAIL = 5000; // oldest points are dropped past this (0 = unlimited)

function setup() {
  createCanvas(windowWidth, windowHeight);

  // open socket
  connect();

  // open cam (browser will ask for camera permission)
  cam = createCapture(VIDEO);
  cam.hide(); // draw it on the canvas instead of as a separate element

  rectMode(CENTER);
}

function draw() {
  background(0);

  // cam
  noTint();
  image(cam, 0, 0, width, height); // webcam feed

  // convert coords
  mapPosition(eyeX, eyeY);

  // current gaze location symbol (crosshair)
  fill(255, 0, 0);
  noStroke();
  rect(screenPosX, screenPosY, 3, 12);
  rect(screenPosX, screenPosY, 12, 3);

  trail.push(createVector(screenPosX, screenPosY)); // data trail
  if (MAX_TRAIL > 0 && trail.length > MAX_TRAIL) trail.shift();

  // gaze drawing
  drawTrail();

  drawStatus();
}

// draw gaze trail (default = simple black line)
function drawTrail() {
  noFill();
  stroke(0);
  strokeWeight(2);
  strokeCap(ROUND);

  for (let i = 1; i < trail.length; i++) {
    const start = trail[i - 1]; // prev point
    const end = trail[i]; // current point

    line(start.x, start.y, end.x, end.y);
  }
}

// small connection indicator, top-left
function drawStatus() {
  if (connected && valid) return;
  noStroke();
  fill(0, 160);
  rectMode(CORNER);
  rect(10, 10, 330, 28, 4);
  rectMode(CENTER);
  fill(255);
  textSize(14);
  textAlign(LEFT, CENTER);
  text(
    connected ? "connected - waiting for valid gaze" : "not connected - is osc_to_websocket.py running?",
    18,
    24
  );
}

// // // HELPERS // // //

// 0 - 1 coords to screen position
// NOTE: Tobii reports gaze relative to the whole monitor, so this only
// lines up when the canvas fills the whole screen (press F).
function mapPosition(x, y) {
  screenPosX = map(x, 0, 1, 0, width);
  screenPosY = map(y, 0, 1, 0, height);
}

// read gaze data from the bridge
function onGaze(m) {
  const nowValid = m.valid === 1;

  if (!nowValid) {
    valid = false;
    recovery = millis() + RECOVERY_MS;
    return;
  }

  if (millis() < recovery) {
    return;
  }

  valid = true;
  eyeX = m.x;
  eyeY = m.y;
}

// open the WebSocket, retrying every second until the bridge is up
function connect() {
  socket = new WebSocket(WS_URL);

  socket.onopen = () => {
    connected = true;
    console.log("connected to " + WS_URL);
  };

  socket.onmessage = (event) => {
    onGaze(JSON.parse(event.data));
  };

  socket.onclose = () => {
    connected = false;
    valid = false;
    setTimeout(connect, 1000);
  };
}

// F = toggle fullscreen (browsers only allow this from a key/mouse press)
// C = clear trail
function keyPressed() {
  if (key === "f" || key === "F") fullscreen(!fullscreen());
  if (key === "c" || key === "C") trail = [];
}

function windowResized() {
  resizeCanvas(windowWidth, windowHeight);
}
