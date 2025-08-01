Johns Hopkins University Applied Physics Laboratory
©2025 The Johns Hopkins University Applied Physics Laboratory LLC

# Core Application README

Core is the central application for the SLAMR01 navigation framework from which all other parts of the application are launched. The navigation framework is based on ROS1 and uses launch files to configure and start the application.

## Running Application

**Note:** various run-time parameters exist in the ROS launch files referenced below and must be set appropriately, such as whether visual output is configured for use with an Argus II user or for use with a VR system for a sighted user.

### Launching Locally from Jetson Processor

If launching the application directly from a Jetson processor with a display connected to the Jetson, it can be helpful to launch the RTabMap and Core parts of the application independently. If developing the Core application, for example, this allows running the RTabMap part of the application conintually and repeatedly launching and closing the Core applicaiton while making changes to code without having to wait for RTabMap and sensor inputs to come back online.

**Launch sequence**:

Terminal 1: launch RTabMap and sensor inputs
```bash
roslaunch core rtabmap.launch
```

Terminal 2: launch Core applications
```bash
roslaunch core core.launch
```

### Launching Remotely from a PC

The application can also be run remotely from a PC, such as to remotely control and monitor the application while running a human subject user study. To do this, the Jetson and remote PC must be on a common local network and the ROS environment variables must be properly set to enable the remote PC and Jetson to communicate over ROS.

For the test settings below, the IP address of each device must be configured as follows:
* Jetson IP Address: 192.168.3.2
* Remote PC IP Address: 192.168.3.1


**Jetson Configuration**

Network Settings:
* IP Address (Static): 192.168.3.2
* Subnet: 255.255.255.0
* Gateway: 192.168.3.1

Set ROS environment variables in the ~/.bashrc file:
```bash
## ROS
export ROS_MASTER_URI=http://192.168.3.2:11311
export ROS_IP=192.168.3.2
```

**Remote PC Configuration**

Network Settings:
* IP Address (Static): 192.168.3.1
* Subnet: 255.255.255.0

**Launch sequence**:

Remote PC Terminal 1:

Run the mapping and core applications on the Jetson as follows:

1. ssh into Jetson:

```bash
ssh -X slamr01@192.168.3.2
```

2. If sending visual output to an Argus II user (rather than to VR for a sighted user) then set the `DISPLAY:` environment variable to `0` in order to make the OpenCV output window open on the Jetson display rather than on the remote PC display.

```bash
export DISPLAY:=0
```

3. Launch mapping and core applications

```bash
roslaunch core core_rtabmap.launch
```

Remote PC Terminal 2:

Run visualization (RVIZ and Core GUI) on the remote PC as follows:

```bash
roslaunch core visualize.launch
```

## .bashrc configuration for Jetson device

These are the application-specific contents of the ~/.bashrc file used on the Jetson AGX Orin test device:

```bash
export PATH=/usr/local/cuda-11.4/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/cuda-11.4/lib64:$LD_LIBRARY_PATH

# CUSTOM OPENCV
export LD_LIBRARY_PATH=/usr/local/opencv_v4.5.5/lib:$LD_LIBRARY_PATH

## ROS Noetic
export ROS_HOME=/home/slamr01/workspace/ros_home
export ROS_MASTER_URI=http://192.168.3.2:11311
export ROS_IP=192.168.3.2
source /opt/ros/noetic/setup.bash
source /home/slamr01/workspace/catkin_ws/devel/setup.bash

alias force_audio='xprop -root -f PULSE_SERVER 8s -set PULSE_SERVER "{dbfef1aa0b064bcf9d30ec3ad0886edb}unix:/run/user/1000/pulse/native"'
force_audio

# time_sync
alias time_sync='source ~/time_sync.sh'

# display resolution for Argus output window
alias set_argus_resolution='~/set_display_resolution_for_argus.sh'
```

## time_sync.sh file on Jetson device

Below are the contests of time_sync.sh. This was added in order to enable the time server on the Jetson to work properly while on the JHUAPL network, however, it never seemed to fix the issue.

```bash
# time_sync.sh file:
systemctl restart systemd-timesyncd.service
```

## set_display_resolution_for_argus.sh file on Jetson device

```bash
# set_display_resolution_for_argus.sh file:
sudo xrandr --auto --output DP-1 --mode 720x480
```

## .bashrc configuration for Remote PC

These are the application-specific contents of the ~/.bashrc file used on the Remote PC test device (running Ubuntu 20.04):

```bash
# ENET
alias enet_share='~/ENET_share.sh setup 192.168.3.0/24'
alias vpn='sudo openconnect gpvpn.jhuapl.edu --protocol=gp'

# OpenCV
export LD_LIBRARY_PATH=/usr/local/opencv_v4.5.5/lib:$LD_LIBRARY_PATH

# For running ROS Master remotely on Jetson
export ROS_MASTER_URI=http://192.168.3.2:11311

# ROS
source /opt/ros/noetic/setup.bash
source /home/slamr01/workspace/catkin_ws/devel/setup.bash

# aliases for Jetson
alias sshjetson="ssh -X slamr01@192.168.3.2"
alias jetson_ros='export ROS_MASTER_URI=http://192.168.3.2:11311 && export ROS_IP=192.168.3.1'
alias apl_ros='export ROS_MASTER_URI=http://192.168.3.2:11311 && export ROS_IP=10.132.193.166'
```

## Troubleshooting

### Bug Fix For OpenAL

If you encounter the following error while running audio feedback:

```bash
[ERROR] [1670431770.604798]: bad callback: <bound method AudioNode.play_audio_callback of <__main__.AudioNode object at 0xffffaa875df0>>
Traceback (most recent call last):
  File "/opt/ros/noetic/lib/python3/dist-packages/rospy/topics.py", line 750, in _invoke_callback
    cb(msg)
  File "/mnt/slamr01_sd/workspace/catkin_ws/src/core/nodes/devices/audio_node.py", line 151, in play_audio_callback
    self.sink.play(sources)
  File "/home/slamr01/.local/lib/python3.8/site-packages/openal/audio.py", line 518, in play
    al.alSourcePlayv(_to_ctypes(sids, al.ALuint), len(sids))
ctypes.ArgumentError: argument 1: <class 'TypeError'>: wrong type
```

This is caused by a bug in OpenAL.  The fix is as follows (in openal/audio.py):

```bash
def play(self, sources):
...
# bug: has inputs reversed
#al.alSourcePlayv(_to_ctypes(sids, al.ALuint), len(sids))

# fix:
al.alSourcePlayv(len(sids), _to_ctypes(sids, al.ALuint))
```



# [DEPRECATED] Core Application README (Old Version of Code)

## Launch files

rtabmap_mapping_rs.launch
 - runs mapping from navmap_core

demo_landmark.launch
 - runs audio, haptics, visual landmarks (ARTag), rtabmap

remote_rviz.launch
 - launch gui window from remote device

core_mapping.launch
core_localization.launch
 - redundant?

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

* gui: a user interface for sending data to the argus for human subject testing
* mycroft_node: a speech interface using mycroft AI
* speech_interface_node: an alternative to mycroft_node using lightweight custom code. Provides a second option for speech input since the Mycroft AI installation can be tricky
* system_gui: A gui for resizing the argus_node OpenCV window.  Can be used during patient testing to align the OpenCV window with the argus video input

* user_feedback_node: Main node for processing user feedback
    * Subscribes to inputs (goals, control signals, objects)
    * Publishes feedback signals (audio, visual, haptics)
* processing
    * crop_img_node: DEPRECATED, but keeping it incase anything in there is useful
    * visual_processing_node: Processes images
        * Subscribes to images
        * Publishes objects
* devices
    * argus_node: Displays images in opencv window for argus display
        * Subscribes to visual feedback signal
    * vr_node: Sends image to oculus go for vr display
        * Subscribes to visual feedback signal
    * haptic_node: drives haptic devices
        * Subscribes to haptic feedback signal
    * [Deprecated] audio_node: Performs text to speech with spatial sound
        * Subscribes to audio feedback signal
        * NOTE: this was moved to AudioDriver class in core and no longer used as an independent node


## Messages

* Audio: text to speak, and location to speak it out
    * TODO: Add more general audio (i.e. sounds that aren't speech)
* Object: type of object, distance to object, object position in pixel space and in 3D space
* Objects: multiple objects
* TactorsMskVal: signal to interface with haptics node


## Source Code

* UserFeedback: Main class for user feedback. 
    * Inputs are fed in (i.e. objects, goals, command signals)
    * Feedback signals are produced (i.e. audio, visual, haptics)
    * Each input modality has its own class, which specifies how to map to feedback signals
    * This class provides logic for combining input modalities 
* FeedbackCommand, FeedbackGoal, FeedbackObjects
    * Each specifies how to map the input to a feedback signal
* Implant
    * Provides functions for cropping images given implant parameters
    * Provides functions for converting between 3d points and pixel poses
* VisualProcessing
    * Converts an image input into objects (to be used as input for UserFeedback)
    * Performs various processing, such as ground removal and noise reduction

### Speech

* SpeechProcessing: Skills (i.e. bring me to landmark) and tts correction
* SpeechRecognition: Performs text to speech

### tts (test-to-speech)

* TTSEngine, TTSGoogle, TTSPyttsx3
    * Perform text to speech
    * TTSEngine is an abstract superclass
    * TTSGoogle and TTSPyttsx3 are subclassses utilizing different tts engines

# Acknowledgements

Research reported in this publication was supported by the National Eye Institute of the National Institutes of Health under Award Number R01EY029741. The content is solely the responsibility of the authors and does not necessarily represent the official views of the National Institutes of Health.