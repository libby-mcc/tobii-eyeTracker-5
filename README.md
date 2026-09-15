## TOBII EYETRACKER 5
*Stream Tobii Eye Tracker 5 data over OSC with Processing and Python.
By Elizabeth McCaffrey, September 2026*

## Overview

## Currently Supported Workflows

| Utility | Description |
| -------- | -------- | 
| [tobii_probe](python/tobii_probe.py)  | Run first to ensure to ensure the system is correctly set-up. This will check if the eye tracker is recognized and that the DLL is accessible | 
| [gaze_console](python/gaze_console.py)  | After the eye tracker is recognized run this to print data to the console. Useful for debugging and ensuring gaze accuracy before a more robust implementation | 
| [gaze_osc](python/gaze_osc.py)  | Once the data stream is confirmed to be functional this script will pass the data over OSC for access in Processing (run this script in tandem with [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/))  | 
| [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/)  | This will recieve the gaze data over OSC from python and draw a simple black line following the gaze path (run this script in tandem with [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/))  | 


