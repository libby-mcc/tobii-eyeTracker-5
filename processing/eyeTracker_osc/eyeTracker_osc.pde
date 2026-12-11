import oscP5.*;
import netP5.*;
import processing.video.*;

// Run python gaze_osc.py and then this Processing sketch
// with Tobii eye tracker 5 for live results

// data streaming
OscP5 osc;
final int PORT = 12001; // arbitrary but must match Python
final int CAMPORT = 0; // 0 will typically return webcam if integrated

// web cam
Capture cam;

// eye coords 0 -> 1
float eyeX;
float eyeY;
boolean valid = false; // gaze validity
int recovery = 0;
final int RECOVERY_MS = 120;

// screen coords 0 -> width or height
float screenPosX;
float screenPosY;

ArrayList<PVector> trail; // trail data

void setup() {
  //size(640, 360);
  fullScreen();
  String[] cameras = Capture.list();

  // open port
  osc = new OscP5(this, PORT);
  println("listening for /gaze on port " + PORT);

  // open cam
  cam = new Capture(this, cameras[CAMPORT]);
  cam.start();

  trail = new ArrayList<PVector>();

  // initialize eye positions
  eyeX = width / 2;
  eyeY = height / 2;

  rectMode(CENTER);
}

void draw() {
  if (cam.available()) {
    cam.read();
  } else {
    println("cam connection failed");
    println("not at cameras["+ CAMPORT + "]");
  }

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
  
  trail.add(new PVector(screenPosX, screenPosY)); // data trail

  // gaze drawing
  drawTrail();
}

// draw gaze trail (default = simple black line)
void drawTrail() {
  noFill();
  stroke(0);
  strokeWeight(2);
  strokeCap(ROUND);

  for (int i = 1; i < trail.size(); i++) {
    PVector start = trail.get(i - 1); // prev point
    PVector end = trail.get(i); // current point

    line(start.x, start.y, end.x, end.y);
  }
}


// // // HELPERS // // //

// 0 - 1 coords to screen position
void mapPosition(float eyeX, float eyeY) {
  screenPosX = map(eyeX, 0, 1, 0, width);
  screenPosY = map(eyeY, 0, 1, 0, height);
}

// read OSC data from Python
void oscEvent(OscMessage m) {
  if (!m.checkAddrPattern("/gaze")) return;
  float x = m.get(0).floatValue();
  float y = m.get(1).floatValue();
  boolean nowValid = (m.get(2).intValue() == 1);

  if (!nowValid) {
    valid = false;
    recovery = millis() + RECOVERY_MS;
    return;
  }

  if (millis() < recovery) {
    return;
  }

  valid = true;
  eyeX = x;
  eyeY = y;

  println(nf(eyeX, 1, 4) + "   " + nf(eyeY, 1, 4) + "   " + (valid == true ? "VALID" : "INVALID"));
}

// close socket when session ends
void dispose() {
  if (osc != null) {
    osc.stop();
    println("osc socket released");
  }
  super.dispose();
}
