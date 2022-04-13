#!/usr/bin/env python

# Python Imports

import os
import sys
import numpy as np
import math
import time
import rospy

from openal import audio, al, loaders
from core_test.msg import *
from rtabmap_ros.srv import *

class AudioLandmark:
    
    def __init__(self):
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio
        

        
        rospy.init_node('audio_driver_node', anonymous=False)
        self.process_frequency = 1
        self.landmarks = []
        
        self.status = True
        self.curr_time = time.time()
        self.curr_landmark_time = time.time()
        self.landmark_update_period = 1
        self.wavsound = loaders.load_wav_file("beep.wav")
        self.sink = audio.SoundSink()
        self.sink.activate()
        self.source = audio.SoundSource()

        #mapping of landmarkID to object wav file
        self.landmark_object_map = {
            0 : "chair.wav",
            1 : "computer.wav",
            2 : "table.wav"
        }

        rospy.Subscriber('landmark_driver_node/driver_data', DriverData, self.process)
        rospy.Subscriber('landmark_driver_node/audio_settings', AudioSettings, self.update_settings)
        rospy.spin()
        

    def process(self, msg):
        
        if not self.status:
            return

        body_pos_map = msg.body_pos_map
        body_look_dir_map = msg.body_look_dir_map
        landmark_location = [0, 1, 0]

        if time.time() - self.curr_landmark_time > self.landmark_update_period:
            self.update_landmarks()
            self.curr_landmark_time = time.time()
            
        if time.time() - self.curr_time < 1/self.process_frequency:
            return

        self.curr_time = time.time()
        print(f"WE ARE AT POSITION {body_pos_map}")
        self.sink.listener.position = body_pos_map
        self.sink.listener.orientation = [
            body_look_dir_map[0], # listener look direction
            body_look_dir_map[1], # ''
            0, # ''
            0, 0, 1]

        self.sink.listener.velocity = [0, 0, 0]
        self.sink.process_listener()
        self.play_sounds(landmark_location)


    def update_landmarks(self):
        try:
            
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))  
            self.landmarks = resp1.landmarks          
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return

    def play_sounds(self, location):

        # sources = []
        # for location in locations:
        #     source = audio.SoundSource()
        #     source.position = list(location)
        #     source.bufferqueue.clear()
        #     source.queue(self.wavsound)
        #     sources.append(source)
        
        # print("sources: ", sources[0])
        
        # self.source = audio.SoundSource()
        # self.source.position = list(location)
        # self.source.bufferqueue.clear()
        # self.source.queue(self.wavsound)
        
        # self.sink.update()
        # self.sink.play(self.source)
        # self.sink.update()
        

        self.source.position = location
        print(f"Playing sound at position {location}")
        self.source.bufferqueue.clear()
        self.source.queue(self.wavsound)
        self.sink.update()

        self.sink.play(self.source)
        self.sink.update()

        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.01)

    def update_settings(self, msg):
        self.status = msg.status

if __name__ == "__main__":
    audio_node = AudioLandmark()    
    