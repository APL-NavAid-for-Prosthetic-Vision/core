#!/usr/bin/env python

# Python Imports
import os
import sys
import numpy as np

# ROS Imports
import rospy
from core_feedback_msgs.msg import Audio

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../core_feedback/src'))
from tts import *


################################################################################
# ROS wrapper for haptic device
################################################################################
class AudioNode:


    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('audio_interface', anonymous=True)

        # Create TTS Engine
        tts_engine: str = rospy.get_param('~tts_engine', "google")
        if (tts_engine == "pyttsx3"):
            self.tts_engine: TTSPyttsx3 = TTSPyttsx3()
        elif (tts_engine == "google"):
            self.tts_engine: TTSGoogle = TTSGoogle()
        else:
            sys.exit("Invalid tts_engine")

        # Subscribers
        rospy.Subscriber("/audio_node/audio", Audio, self.audio_callback, queue_size = 1)

        # Keep python alive
        rospy.spin()


    # Audio Callback
    def audio_callback(self, msg: Audio):
        
        
        location = [msg.location.x, msg.location.y, msg.location.z]
        self.tts_engine.speak(msg.text, location)


# main function
if __name__ == '__main__':
    
    an = AudioNode()