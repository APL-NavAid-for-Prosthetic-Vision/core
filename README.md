# CORE

## Description
Contains main launch files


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
    * audio_node: Performs text to speech with spatial sound
        * Subscribes to audio feedback signal
    * haptic_node: drives haptic devices
        * Subscribes to haptic feedback signal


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