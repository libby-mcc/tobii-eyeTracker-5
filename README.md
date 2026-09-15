## TOBII EYETRACKER 5
*Stream Tobii Eye Tracker 5 data over OSC with Processing and Python. <br></br>
By Elizabeth McCaffrey, September 2026*

## Overview
These scripts allow for the use of the on board SDK of the Tobii Eye Tracker 5 to read OSC gaze data. This OSC data is currently configured to be recieved in the Processing IDE for further manipulation. However the workflow can most likely be ported for other applications. <br><br>

## Introduction to the Tobii Eyetracker 5
The Tobii Eyetracker 5 is a peripheral device used for advanced eye and head tracking. It is specifically optimized for video games, however its capabilities can extend beyond this use case for applications on more general visual and interactive experiences. The purpose of this repo is to leaverage these opportunities in an accessible and approachable way.
<br><br>
When you first plug in the device it should automatically download the relevant drivers and software called Tobii Experience (wait at least 5 minutes, it should launch automatically). If it does not download automatically install the drivers at the official page [here](https://gaming.tobii.com/getstarted/?srsltid=AU7gw4XgtPYgGvYvnDbtMs2F8SDHggiFWfRsGZuBNy3NkN31j65xdJk5). Once in the software you can calibrate the device according to you current viewing position by follow the on screen directions. Select the gear icon to access settings and then select improve calibration. After this inital calibration you can move forward and capture the OSC data for yourself. Note: if you ever significantly change your viewing position I would suggest quickly re-calibrating the device.
<br><br>
According to the guidelines of the Tobii Eyetracker 5 it is not permitted to be used for research purposes, or data storing.
From the [Tobii terms and conditions page](https://gaming.tobii.com/tobii-eye-tracking-end-user-license-use-agreement/?srsltid=AU7gw4VvDys-qOlZhOFq-F52LHo7gEqFkNORSDuRxyKdDBYeAkifx1Sr):
*1.1 You are hereby granted a license to use Tobii Eye Tracking solely for your own use, which includes Interactive Use. “Interactive Use” is the use of Eye Tracking Data as a user input for interactive experiences in games or other software, excluding the right to store Eye Tracking Data, or transfer Eye Tracking Data to another computing device or network. “Eye Tracking Data” is data about a user’s eye gaze, pupil size, facial expression, behaviour, presence, head pose or position from Tobii Eye Tracking, in raw or processed form, on its own or in combination with other information.*
<br><br>
When using this software and device please ensure to follow the regulations and terms of use.



## Currently Supported Workflows

| Utility | Description |
| -------- | -------- | 
| [tobii_probe](python/tobii_probe.py)  | Run first to ensure to ensure the system is correctly set-up. This will check if the eye tracker is recognized and that the DLL is accessible | 
| [gaze_console](python/gaze_console.py)  | After the eye tracker is recognized run this to print data to the console. Useful for debugging and ensuring gaze accuracy before a more robust implementation | 
| [gaze_osc](python/gaze_osc.py)  | Once the data stream is confirmed to be functional this script will pass the data over OSC for access in Processing (run this script in tandem with [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/))  | 
| [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/)  | This will recieve the gaze data over OSC from python and draw a simple black line following the gaze path (run this script in tandem with [tobii_eyeTrack5_osc_reciever](processing/eyeTracker_osc/))  | 


