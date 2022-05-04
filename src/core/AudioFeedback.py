#!/usr/bin/env python

# Python Imports
import rospy

import numpy as np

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
        #self.landmark_sources_map = self.create_sources_map(self.object_text_map)

        self.landmarks = []
        # ROS publishers
        self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D)
        
    def create_sources(self, objects_text_map):
        sources_msg = AudioSource()
        positions = []
        text = []
        for k, v in objects_text_map.items():
            positions.append()

    def create_sources_map(self, objects_text_map):
        
        landmark_sources_map = {} 

        for k, v in objects_text_map.items():
            landmark_sources_map[k] = self.engine.create_source(v)
            print(f"Created {v}")

        return landmark_sources_map

    def process_landmarks(self, body_pos_map, body_look_dir_map, landmarks):

        self.curr_body_pos_map = np.array(body_pos_map)
        self.curr_body_look_dir_map = np.array(body_look_dir_map)
        self.landmarks = np.array(landmarks)
        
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

        self.play_sounds(close_landmarks)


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
    

    

    

        # state = al.ALint(0)
        # if len(sources) == 0:
        #     return
        # self.update_source_state(sources[0], state)
        # while(state.value == al.AL_PLAYING):
        #     self.update_source_state(sources[0], state)
        #     time.sleep(0.01)