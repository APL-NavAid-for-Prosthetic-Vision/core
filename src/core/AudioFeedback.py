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
    OBSTACLE = 1
    LANDMARK = 2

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
        self.mode = AudioMode.LANDMARK
        self.enable_feedback = True
        self.feedback_update_rate = 6
        self.dist_threshold = 5.0 #in feet
        self.secondary_dist_threshold = 20.0 #in feet
        self.speech_period = 3.0
        self.speech_segment_length_period = 7.0 #every n seconds, announce segment length if we're path planning

        self.announce_percent_change = 0.4 #how much percentage change to announce distance
        self.audio_cnt = 0
    
        #mapping of landmarkID to object wav file
        self.object_text_map = {
            5 : "chair",
            13 : "monitor",
            10 : "table",
            2 : "laptop",
            12 : "bed", 
            9 : "pillow",
            3 : "piano"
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

    def play_goal_audio(self):
        play_goal_audio_msg = PlayAudio(0, True, ["goal reached!"], self.position)
        self.pubPlayAudio.publish(play_goal_audio_msg)

    def process_landmarks(self, body_pos_map, body_look_dir_map, landmarks):
        
        listener_msg = AudioListener()
        self.position = np.copy(body_pos_map)
        
        orientation = [
            body_look_dir_map[0],
            body_look_dir_map[1],
            body_look_dir_map[2],
            0,0,1
        ]

        velocity = [0,0,0]

        listener_msg.position = self.position
        listener_msg.orientation = orientation
        listener_msg.velocity = velocity

        self.pubAudioListener.publish(listener_msg)

        if time.time() - self.curr_time < self.speech_period:
            return
        self.curr_time = time.time()

        sequential = False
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
            distance = 3.28084 * distance #feet conversion

            
            if landmark.landmarkId not in self.object_distance_saved_map.keys():
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            if distance < self.dist_threshold:
                announce_dist = True

            saved_distance = self.object_distance_saved_map[landmark.landmarkId]

            if abs(saved_distance - distance) > saved_distance * self.announce_percent_change:
                if distance <= self.secondary_dist_threshold:
                    announce_dist = True
                
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            
            text = self.object_text_map[landmark.landmarkId]
            
            if announce_dist:
                text = text + f" {round(distance)} feet"
                positions.append(location)
                words.append(text)

        #print(self.object_distance_saved_map)
        positions = np.array(positions).flatten()
        play_audio_msg = PlayAudio()
        self.audio_cnt += 1
        play_audio_msg.seq_id = self.audio_cnt
        play_audio_msg.use_openal = True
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

    def get_segment_length(self, path):
        total_seg_length = 0.0
        for i in range(1, path.shape[1]):
            total_seg_length += np.linalg.norm(path[0:3, i] - path[0:3, i - 1])
        return total_seg_length

    def announce_segment_length(self, segment_length, position):    
        words = []         
        words.append(f"Total distance remaining {round(3.28084 * segment_length)} feet")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = position + np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)


    
    def announce_path(self, path, position):
        dir_towards_path = path[:2, 1]
        next_node_distance = np.linalg.norm(dir_towards_path)
        ang_oclock = int(-1 * ((math.atan2(dir_towards_path[1], dir_towards_path[0])/np.pi*180) // 30) % 12)
        if ang_oclock == 0:
            ang_oclock = 12
        rospy.logerr(f"{ang_oclock} o'clock. {round(3.28084 * next_node_distance)} feet")
        words = []         
        words.append(f"{ang_oclock} o'clock. {round(3.28084 * next_node_distance)} feet")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = position + np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)

        


            