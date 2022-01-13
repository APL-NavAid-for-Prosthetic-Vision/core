# CORE TEST

## Descriptions
Contains nodes and launch files for integration testing.

## Launch files
* Devices
    * argus_hst.launch: Launch argus output window for human subject testing
    * argus.launch: Test argus node
    * audio.launch: Test audio node
    * vr.launch: Test vr node
    * TODO: add haptics test
* GUI
    * argus_gui.launch: Launches argus output window and human subject testing gui
    * gui.launch: Launches human subject testing gui
    * vr_gui.launch: Launches vr and human subject testing gui
* Sensors
    * NOTE: THESE ARE DEPRECATED, BUT I DIDN'T DELETE THEM IN CASE THEY CONTAIN USEFUL CODE
    * realsense.launch: Test realsense camera
    * realsense_vr.launch: Test realsense camera with vr display
    * realsense_vr_aruco.launch: Test realsense camera and AR tag detection with vr display
    * realsense_vr_gazedirect.launch: Test realsense camera and AR tag detection and gaze directing with vr display   

## Nodes
* pub_audio: Publish audio signal to test audio node
* pub_grid: Publish visual signal to test argus/vr nodes