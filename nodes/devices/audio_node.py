#!/usr/bin/env python

# Python Imports
import os
import sys
import numpy as np

# ROS Imports
import rospy

# Custom Imports
from core.msg import Audio
from core import tts


################################################################################
# ROS wrapper for haptic device
################################################################################
class AudioNode:


    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('audio_node', anonymous=True)

        # Create TTS Engine
        tts_engine: str = rospy.get_param('~tts_engine', "google")
        if (tts_engine == "pyttsx3"):
            self.tts_engine: tts.TTSPyttsx3 = tts.TTSPyttsx3()
        elif (tts_engine == "google"):
            self.tts_engine: tts.TTSGoogle = tts.TTSGoogle()
        else:
            sys.exit("Invalid tts_engine")

        # Subscribers
        rospy.Subscriber("/audio_node/audio_input", Audio, self.audio_callback, queue_size = 1)

        # Keep python alive
        rospy.spin()


    # Audio Callback
    def audio_callback(self, msg: Audio):
        
        location = [msg.location.x, msg.location.y, msg.location.z]
        self.tts_engine.speak(msg.text, location)


# main function
if __name__ == '__main__':
    
    an = AudioNode()