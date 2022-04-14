#!/usr/bin/env python

# Python Imports

import os
import sys
import numpy as np
from core.utility import *

import time

# ROS Imports
import rospy
import tf
import tf_conversions

from rospy.core import rospyinfo
from std_msgs.msg import UInt8
from std_msgs.msg import Bool
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark
from geometry_msgs.msg import PoseWithCovarianceStamped
from geometry_msgs.msg import Transform
from openal import audio, al, loaders
import cv2


class SoundDemo:

    def __init__(self):

        self.landmarks = []
        rospy.init_node('sound_demo_node', anonymous=False)
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback)
        self.wavsound = loaders.load_wav_file("beep.wav")
        self.num = 0
        self.sink = audio.SoundSink()
        self.sink.activate()
        self.source = audio.SoundSource()
        self.y = 5

        rospy.spin()
        

    def play_sound(self, location: list = [0, 0, 0]):

        self.source.position = location
        self.source.bufferqueue.clear()
        self.source.queue(self.wavsound)
        self.sink.update()

        print(f"playing sound at location: {location}")
        self.sink.play(self.source)
        self.sink.update()

        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.1)




    def update_landmarks(self):
        try:
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return
        
        self.landmarks = resp1.landmarks


    def pose_callback(self, msg):
        
        
        self.num += 1
        if self.num % 10 == 0:
            self.update_landmarks()
            self.num = self.num % 10
        
        if len(self.landmarks) == 0:
            return 

        
        # landmark locations
        landmark_locations = []
        for landmark in self.landmarks:
            R_map2landmark_quat = [
                landmark.landmarkPose_WorldCoords.rotation.x,
                landmark.landmarkPose_WorldCoords.rotation.y,
                landmark.landmarkPose_WorldCoords.rotation.z,
                landmark.landmarkPose_WorldCoords.rotation.w
            ]
            R_map2landmark = tf.transformations.quaternion_matrix(R_map2landmark_quat)
            R_map2landmark = R_map2landmark[:3,:3]
            t_map2landmark = [
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ]
            T_map2landmark = BuildXfm3D(R_map2landmark, t_map2landmark)
            landmark_location_map = T_map2landmark[:3,3]
            landmark_locations.append(landmark_location_map)

        # listener location
        t_map2body = [
            msg.pose.pose.position.x,
            msg.pose.pose.position.y,
            msg.pose.pose.position.z
        ]
        R_map2body_quat = [
            msg.pose.pose.orientation.x,
            msg.pose.pose.orientation.y,
            msg.pose.pose.orientation.z,
            msg.pose.pose.orientation.w,
        ]
        R_map2body = tf.transformations.quaternion_matrix(R_map2body_quat)
        R_map2body = R_map2body[:3,:3]
        T_map2body = BuildXfm3D(R_map2body, t_map2body)

        body_pos_map = T_map2body[:3,3]
        body_look_dir_map = R_map2body.dot(np.array((1,0,0)))
        body_look_dir_map[2] = 0        
        
        # configure sink
        self.sink.listener.position = body_pos_map
        self.sink.listener.orientation = [
            body_look_dir_map[0], # listener look direction
            body_look_dir_map[1], # ''
            body_look_dir_map[2], # ''
            0, 0, 1]    # up direction
        self.sink.listener.velocity = [0, 0, 0]
        self.sink.process_listener()
        
        print(f"we are at position: {body_pos_map}")
        # process source
        for landmark_location in landmark_locations:
            self.play_sound(location=landmark_location)

        # # debug
        # rospy.logerr("\nR_map2landmark:")
        # print(R_map2landmark)
        # rospy.logerr("\nT_map2landmark:")
        # print(T_map2landmark)
        # rospy.logerr("\nT_landmark2map:")
        # print(T_landmark2map)
        # rospy.logerr("\nIdentity?:")
        # print(T_landmark2map.dot(T_map2landmark))
        # xyz = T_landmark2map[:3, 3]
        # rospy.logerr("\nCoords")
        # print(xyz)


if __name__ == '__main__':
    rospy.wait_for_service('/rtabmap/landmarks_available')
    print("Landmarks are now available!")
    sound_demo = SoundDemo()
