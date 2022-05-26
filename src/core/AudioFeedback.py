#!/usr/bin/env python

# Python Imports
from enum import Enum
from openal import audio, al, loaders

import rospy
import time

import math

import numpy as np

from core.msg import Audio3D, AudioListener, AudioSource, PlayAudio
from rtabmap_ros.srv import *
from geometry_msgs.msg import Point


class AudioMode(Enum):
    TARGET_LANDMARK = 1

class AudioFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for audio feedback.
    """    
    
    def __init__(self):
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio

        # Application parameters
        self.mode = AudioMode.TARGET_LANDMARK
        self.enable_feedback = True
        self.feedback_update_rate = 6
        self.dist_threshold = 12.0
        self.speech_period = 2.0
    

        self.announce_percent_change = 0.1
        self.audio_cnt = 0
    
        #mapping of landmarkID to object wav file
        self.object_text_map = {

            0 : "chair",
            8 : "monitor",
            7 : "table",
            6 : "laptop",
            4 : "bed", 
            9 : "pillow",
            3 : "piano",
            2 : "wall"

        }

        self.object_distance_saved_map = {}
        

        #self.landmark_sources_map = self.create_sources_map(self.object_text_map)

        # Application state
        self.curr_time = time.time()
        self.landmarks = []

        # ROS publishers
        self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D, queue_size=1)
        self.pubAudioSource = rospy.Publisher("/feedback/audioSource", AudioSource, queue_size=1)
        self.pubAudioListener = rospy.Publisher("/feedback/audioListener", AudioListener, queue_size=1)
        self.pubPlayAudio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)


    def process_landmarks(self, body_pos_map, body_look_dir_map, landmarks):
        
        listener_msg = AudioListener()
        position = body_pos_map
        
        orientation = [
            -body_look_dir_map[0],
            -body_look_dir_map[1],
            -body_look_dir_map[2],
            0,0,1
        ]

        velocity = [0,0,0]

        listener_msg.position = position
        listener_msg.orientation = orientation
        listener_msg.velocity = velocity

        self.pubAudioListener.publish(listener_msg)

        if time.time() - self.curr_time < self.speech_period:
            return
        self.curr_time = time.time()

        sequential = True
        positions = []
        words = []
        for landmark in landmarks:
            
            announce_dist = False
            if landmark.landmarkId not in self.object_text_map:
                continue

            location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ])

            distance = np.linalg.norm(location - body_pos_map)
            
            if landmark.landmarkId not in self.object_distance_saved_map.keys():
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            saved_distance = self.object_distance_saved_map[landmark.landmarkId]
            
            if abs(saved_distance - distance) > saved_distance * self.announce_percent_change:
                announce_dist = True
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            
            text = self.object_text_map[landmark.landmarkId]
            
            if announce_dist:
                text = text + f" {distance:.1f} meters"

            if distance < self.dist_threshold or announce_dist:
                positions.append(location)
                words.append(text)

        print(self.object_distance_saved_map)
        positions = np.array(positions).flatten()

        play_audio_msg = PlayAudio()
        self.audio_cnt += 1
        play_audio_msg.seq_id = self.audio_cnt
        play_audio_msg.sequential = sequential
        play_audio_msg.words = words
        play_audio_msg.positions = positions
        self.pubPlayAudio.publish(play_audio_msg)
        
        
    

        # state = al.ALint(0)
        # if len(sources) == 0:
        #     return
        # self.update_source_state(sources[0], state)
        # while(state.value == al.AL_PLAYING):
        #     self.update_source_state(sources[0], state)
        #     time.sleep(0.01)