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
        self.speech_period = 3
        self.landmarks = []
        
        self.listing = False
        self.listing_lock = Lock()

        self.status = True
        self.curr_time = time.time()
        self.curr_landmark_time = time.time()
        self.landmark_update_period = 0.5
        self.wavsound = loaders.load_wav_file("beep.wav")
        self.sink = audio.SoundSink()
        self.sink.activate()
        #self.source = audio.SoundSource()
        self.landmark_dist_thresh = 1

        self.engine = TTSGoogle()        

        #mapping of landmarkID to object wav file
        self.object_text_map = {
            0 : "chair",
            8 : "monitor",
            7 : "table",
            6 : "laptop",
            5 : "bed", 
            9 : "pillow",
            3 : "piano",
            2 : "wall"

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
        
        #allow only one listing call
        if self.listing:
            return
        
        print("Enter listing!")
        self.listing = True
        #print(f"AL PLAYING IS: {al.AL_PLAYING}")

        #create new custom sources for listing locations and distances of landmarks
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
            #print(f"landmark {landmark.landmarkId} distance: {dist} meters")
            dist_text = f"{dist:.1f} meters"
            source, sounddata = self.engine.append_new_source(self.object_text_map[landmark.landmarkId], dist_text)
            source.queue(sounddata)
            source.position = location
            sources.append(source)

        def dist_sort_fn(source):
            return np.linalg.norm(self.curr_body_pos_map - source.position)
        
        sources.sort(key=dist_sort_fn)

        print("done creating sources")
        print(f"number of sources: {len(sources)}")
        source_num = 0

        #play sources sequentially
        for source in sources:
            print(f"source {source_num} started")
            self.sink.update()
            self.sink.play(source)
            self.sink.update()
            state = al.ALint(0)
            
            print(f"source{source_num} state value is {state.value}")
            # al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            self.update_source_state(source, state)
            print(f"source{source_num} state value changed to {state.value}")
            while(state.value == al.AL_PLAYING):
                # al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state
                self.update_source_state(source, state)
                print(f"source {source_num} is playing")
                time.sleep(0.01)
            source_num += 1
            

        #unblock listing
        self.listing = False
    
    #gets the corresponding source and sets the state flag passed in
    #if the source doesn't exist, set state value to stopped
    def update_source_state(self, source, state):
        if source in self.sink._sources:
            sid = self.sink._sources[source]
            al.alGetSourcei(sid, al.AL_SOURCE_STATE, state)
            return
        state.value = al.AL_STOPPED
        

        
    
    def process(self, msg):
        
        #always updating current pose information to allow for constant localization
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
        self.sink.process_listener()

        #blocking for landmark listing
        if not self.status or self.listing:
            return

        #update landmarks every {self.landmark_update_period} seconds
        if time.time() - self.curr_landmark_time > self.landmark_update_period:
            self.update_landmarks()
            self.curr_landmark_time = time.time()
        
        #speak every {self.speech_period} seconds
        if time.time() - self.curr_time < self.speech_period:
            return

        
        #checking if landmarks are within threshold {self.landmark_dist_thresh}
        close_landmarks = {}
        for landmark in self.landmarks:
            location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ])

            dist = np.linalg.norm(self.curr_body_pos_map - location)
            print(f"landmark {landmark.landmarkId} distance: {dist} meters")

            if dist < self.landmark_dist_thresh:
                close_landmarks[landmark.landmarkId] = location

        self.curr_time = time.time()

        self.play_sounds(close_landmarks)

    #this updates all landmarks not just selected
    def update_landmarks(self):
        try:
            
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))  
            self.landmarks = resp1.landmarks          
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return

    #makes a source ready to be played
    def queue_source(self, source, sounddata):
        source.bufferqueue.clear()
        source.queue(sounddata)

    def play_sounds(self, close_landmarks: dict):
        sources = []
        source_state_map = {}
        for id, location in close_landmarks.items():
            if id not in self.landmark_sources_map.keys():
                continue
            source, sounddata = self.landmark_sources_map[id]
            source.position = location
            self.queue_source(source, sounddata)
            sources.append(source)
            source_state_map[source] = al.ALint(0)


        
        self.sink.update()
        self.sink.play(sources)
        self.sink.update()

        for source, state in source_state_map.items():
            self.update_source_state(source, state)

        while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
            for source, state in source_state_map.items():
                self.update_source_state(source, state)
            time.sleep(0.02)

        # state = al.ALint(0)
        # if len(sources) == 0:
        #     return
        # self.update_source_state(sources[0], state)
        # while(state.value == al.AL_PLAYING):
        #     self.update_source_state(sources[0], state)
        #     time.sleep(0.01)

    def update_settings(self, msg):
        self.status = msg.status
        self.landmark_dist_thresh = msg.landmark_dist_thresh
        self.speech_period = msg.speech_period

if __name__ == "__main__":
    audio_node = AudioLandmark()    
    