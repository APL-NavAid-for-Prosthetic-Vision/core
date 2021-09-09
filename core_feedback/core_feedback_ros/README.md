# CORE_FEEDBACK_ROS

## Description
ROS wrapper for user feedback source code

## Nodes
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
    * haptics_node: drives haptic devices
        * Subscribes to haptic feedback signal