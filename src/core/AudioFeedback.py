#!/usr/bin/env python

# Python Imports
import rospy

from openal import audio, al, loaders
from core.msg import Audio3D, AudioListener, AudioSource
from rtabmap_ros.srv import *

class AudioFeedback:
    
    def __init__(self):
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio

        # self.wavsound = loaders.load_wav_file("beep.wav")
        # self.sink = audio.SoundSink()
        # self.sink.activate()
        # self.source = audio.SoundSource()

        self.wavfile = "beep.wav"

        #mapping of landmarkID to object wav file
        self.landmark_object_map = {
            0 : "chair.wav",
            1 : "computer.wav",
            2 : "table.wav"
        }

        # ROS publishers
        self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D)
        

    def process_landmarks(self, body_pos_map, body_look_dir_map, landmark_locations):

        landmark_location = landmark_locations[0]
        #landmark_location = [0, 1, 0]

        listener = AudioListener
        listener.position.x = body_pos_map[0]
        listener.position.y = body_pos_map[1]
        listener.position.z = body_pos_map[2]
        listener.orientation = [
            body_look_dir_map[0], # listener look direction
            body_look_dir_map[1], # ''
            0,                    # ''
            0, 0, 1]              # up direction
        listener.velocity.x = 0
        listener.velocity.y = 0
        listener.velocity.z = 0

        source = AudioSource
        source.position.x = landmark_location[0]
        source.position.y = landmark_location[1]
        source.position.z = landmark_location[2]
        source.wavfile = self.wavfile

        msg = Audio3D
        msg.listener = listener
        msg.source = source

        self.pubFeedbackAudio3D(msg)
    