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

import atexit


src_dir = os.path.join(os.path.dirname(__file__), '../../../')
sys.path.insert(0, src_dir)
from haptic.HapticDevice import HapticDevice
from haptic.HapticPattern import HapticPattern


class HapticDemo:
    
    def __init__(self):

        rospy.init_node('haptic_demo_node', anonymous=False)
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback)
        
        self.device = HapticDevice()
        print("HAPTIC DEVICE LAUNCHED")
        self.patterns = [HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern()]
        
        self.patterns[0].addActuation(0, 0, 0.02, 127)
        self.patterns[1].addActuation(1, 0, 0.02, 127)
        self.patterns[2].addActuation(2, 0, 0.02, 127)
        self.patterns[3].addActuation(3, 0, 0.02, 127)
        self.patterns[4].addActuations([1, 2], [0, 0], [0.05, 0.05], [32, 32])
        self.patterns[5].addActuations([3, 6], [0, 0], [0.05, 0.05], [127, 127])
        self.patterns[6].addActuations([0, 6], [0, 0], [0.05, 0.05], [127, 127])
        
        atexit.register(self.exit_callback)
        self.landmarks = []
        self.num = 0
        rospy.spin()

    def exit_callback(self):

        for pattern in self.patterns:
            pattern.playPattern(self.device)
        
        time.sleep(0.5)
        

    def pose_callback(self, msg):

        self.num += 1
        if self.num % 6 == 0:
            self.update_landmarks()
            self.num = self.num % 6

        if len(self.landmarks) == 0:
            return

        R_map2landmark_quat = [
                self.landmarks[0].landmarkPose_WorldCoords.rotation.x,
                self.landmarks[0].landmarkPose_WorldCoords.rotation.y,
                self.landmarks[0].landmarkPose_WorldCoords.rotation.z,
                self.landmarks[0].landmarkPose_WorldCoords.rotation.w
            ]

        R_map2landmark = tf.transformations.quaternion_matrix(R_map2landmark_quat)
            
        R_map2landmark = R_map2landmark[:3,:3]
        t_map2landmark = [
                self.landmarks[0].landmarkPose_WorldCoords.translation.x,
                self.landmarks[0].landmarkPose_WorldCoords.translation.y,
                self.landmarks[0].landmarkPose_WorldCoords.translation.z
            ]
        T_map2landmark = buildXfm3D(R_map2landmark, t_map2landmark)
        landmark_location_map = T_map2landmark[:3,3]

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
        T_map2body = buildXfm3D(R_map2body, t_map2body)

        body_pos_map = T_map2body[:3,3]
        body_look_dir_map = R_map2body.dot(np.array((1,0,0)))
        body_look_dir_map[2] = 0
        
        dir_from_pose_2_landmark_map = np.subtract(landmark_location_map, body_pos_map)

        def angle_deg(u, v):

            return np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))

        angle = angle_deg(body_look_dir_map, dir_from_pose_2_landmark_map)
        
        if angle >= 5 and angle < 45:
            self.patterns[2].playPattern(self.device)
        elif angle >= 45 and angle < 150:
            self.patterns[3].playPattern(self.device)
        elif angle >= 150:
            self.patterns[5].playPattern(self.device)
        elif angle <= -5 and angle > -45:
            self.patterns[1].playPattern(self.device)
        elif angle <= -45 and angle > -150:
            self.patterns[0].playPattern(self.device) 
        elif angle <= -150:
            self.patterns[6].playPattern(self.device)
        
        return
        

    def update_landmarks(self):
        try:
            #query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            query_service = rospy.ServiceProxy('/rtabmap/selected_landmarks', SelectedLandmarks)
            #resp1 = query_service(LandmarksQueryRequest(False, 20.0))
            resp1 = query_service(SelectedLandmarksRequest(True))
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return
        
        self.landmarks = resp1.landmarks

if __name__ == '__main__':
    #rospy.wait_for_service('/rtabmap/landmarks_available')
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    hd_node = HapticDemo()
    
