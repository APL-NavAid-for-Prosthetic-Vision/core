#!/usr/bin/env python

# Python Imports


import os
import sys
import numpy as np
import math
import time
import rospy
from threading import Lock

from openal import audio, al, loaders
from core.msg import *
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark
from core.tts.TTSGoogle import TTSGoogle

class AudioLandmark:
    
    def __init__(self):
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio
        

        
        rospy.init_node('audio_driver_node', anonymous=False)
        self.process_period = 3
        self.landmarks = []
        
        self.listing = False
        self.listing_lock = Lock()

        self.status = True
        self.curr_time = time.time()
        self.curr_landmark_time = time.time()
        self.landmark_update_period = 1
        self.wavsound = loaders.load_wav_file("beep.wav")
        self.sink = audio.SoundSink()
        self.sink.activate()
        #self.source = audio.SoundSource()

        self.engine = TTSGoogle()        

        #mapping of landmarkID to object wav file
        self.object_text_map = {
            7 : "chair",
            8 : "monitor",
            9 : "table",
            6 : "laptop"
        }
        self.landmark_sources_map = self.create_sources_map(self.object_text_map)


        self.i = 0

        rospy.Subscriber('landmark_node/driver_data', DriverData, self.process)
        rospy.Subscriber('landmark_node/audio_settings', AudioSettings, self.update_settings)
        rospy.Subscriber('landmark_node/list_landmarks', ListLandmarks, self.list_landmarks)
        rospy.spin()
        
    def create_sources_map(self, objects_text_map):
        
        landmark_sources_map = {} 

        for k, v in objects_text_map.items():
            landmark_sources_map[k] = self.engine.create_source(v)
            print(f"Created {v}")

        return landmark_sources_map

    def list_landmarks(self, msg):
        
        if self.listing:
            return
            
        self.listing = True
        
        sources = []
        for landmark in self.landmarks:
            
            
            if landmark.landmarkId not in self.landmark_sources_map.keys():
                continue

            location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ])

            dist = np.linalg.norm(self.curr_body_pos_map - location)
            print(f"landmark {landmark.landmarkId} distance: {dist} meters")
            dist_text = f"{dist:.1f} meters"
            source, sounddata = self.engine.append_new_source(self.object_text_map[landmark.landmarkId], dist_text)
            source.queue(sounddata)
            source.position = location
            sources.append(source)
        
        for source in sources:
            self.sink.update()
            self.sink.play(source)
            self.sink.update()
            state = al.ALint(0)
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            while(state.value == al.AL_PLAYING):
                al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
                time.sleep(0.1)
            time.sleep(1)

        
        self.listing = False
        
    
    def process(self, msg):
        
        
        self.curr_body_pos_map = np.array(msg.body_pos_map)
        self.curr_body_look_dir_map = msg.body_look_dir_map
        
        

        self.sink.listener.position = self.curr_body_pos_map
        self.sink.listener.velocity = [0, 0, 0]
        self.sink.listener.orientation = [
            self.curr_body_look_dir_map[0], # listener look direction
            self.curr_body_look_dir_map[1], # ''
            self.curr_body_look_dir_map[2], # ''
            0, 0, 1
        ]

        if not self.status or self.listing:
            return

        if time.time() - self.curr_landmark_time > self.landmark_update_period:
            self.update_landmarks()
            self.curr_landmark_time = time.time()
            
        if time.time() - self.curr_time < self.process_period:
            return


        landmark_dist_thresh = 5
        close_landmarks = {}
        for landmark in self.landmarks:
            location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ])

            dist = np.linalg.norm(self.curr_body_pos_map - location)
            print(f"landmark {landmark.landmarkId} distance: {dist} meters")

            if dist < landmark_dist_thresh:
                close_landmarks[landmark.landmarkId] = location

        self.curr_time = time.time()

        
        
        #self.sink.process_listener()
        self.play_sounds(close_landmarks)


    def update_landmarks(self):
        try:
            
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))  
            self.landmarks = resp1.landmarks          
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return

    def queue_source(self, source, sounddata):
        source.bufferqueue.clear()
        source.queue(sounddata)

    def play_sounds(self, close_landmarks: dict):
        sources = []
        for id, location in close_landmarks.items():
            if id not in self.landmark_sources_map.keys():
                continue
            source, sounddata = self.landmark_sources_map[id]
            source.position = location
            self.queue_source(source, sounddata)
            sources.append(source)
        
        self.sink.update()
        self.sink.play(sources)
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
    