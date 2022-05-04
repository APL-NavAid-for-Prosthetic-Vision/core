#!/usr/bin/env python

# Python Imports
import sys

# ROS Imports
import rospy

# Custom Imports
from core.msg import AudioTTSLocation
from core import tts


################################################################################
# ROS wrapper for Audio TTS device
################################################################################
class AudioTTSNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('audio_tts_node', anonymous=True)

        # Create TTS Engine
        tts_engine: str = rospy.get_param('~tts_engine', "google")
        if (tts_engine == "pyttsx3"):
            self.tts_engine: tts.TTSPyttsx3 = tts.TTSPyttsx3()
        elif (tts_engine == "google"):
            self.tts_engine: tts.TTSGoogle = tts.TTSGoogle()
        else:
            sys.exit("Invalid tts_engine")

        # Subscribers
        rospy.Subscriber("/feeback/audio_tts", AudioTTSLocation, self.audio_callback, queue_size = 1)

        # Keep python alive
        rospy.spin()


    # Audio Callback
    def audio_callback(self, msg: AudioTTSLocation):
        
        location = [msg.location.x, msg.location.y, msg.location.z]
        self.tts_engine.speak(msg.text, location)


# main function
if __name__ == '__main__':
    
    an = AudioNode()