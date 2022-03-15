#!/usr/bin/env python

# Python Imports


import os
import sys
import numpy as np
import math

from utils import *

import time

# ROS Imports
import rospy
import tf
import tf_conversions
from tf.transformations import quaternion_matrix

from rospy.core import rospyinfo
from std_msgs.msg import UInt8
from std_msgs.msg import Bool
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark
from geometry_msgs.msg import PoseWithCovarianceStamped
from geometry_msgs.msg import Transform
from sensor_msgs.msg import Image
from nav_msgs.msg import Path as NavPath

from cv_bridge import CvBridge

import atexit

#Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback/src'))
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback_ros/cfg/load'))
from implant_crop_cfg import implant_crop_cfg
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))
from argus_landmark import ArgusLandmark
from haptic_landmark import HapticLandmark
from audio_landmark import AudioLandmark

class LandmarkDriver:
    def __init__(self):
        self.landmarks = []
        self.num = 0
        rospy.init_node('landmark_driver_node', anonymous=False)
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback)
        #rospy.Subscriber("/republish/0_rrt_pre_smooth", NavPath, self.path_callback)
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)
        self.cv_bridge = CvBridge()
        cfg = implant_crop_cfg()
        self.implant_crop = ImplantCrop(cfg)
        
        self.listener = tf.TransformListener()
        self.argus = ArgusLandmark(self.implant_crop)
        
        self.haptics = HapticLandmark()
        # while(True):
        #     print("made it here!")
        #self.audio = AudioLandmark()

        

        rospy.spin()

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
        
        return


    def get_landmark_locations(self):
        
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
        
        return landmark_locations

    def get_body_location(self, msg):
        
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

        return body_pos_map, body_look_dir_map

    


    def path_callback(self, msg):

        
        # Get TF tranform from world to cameras
        try:
            (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            return
        F = quaternion_matrix(rot)
        F[0:3, 3] = np.array(trans)

        # Convert ros message to python
        path = np.zeros((4, len(msg.poses)))
        path[3, :] = np.ones(len(msg.poses))
        for (i, pose_stamped) in enumerate(msg.poses):
            path[0, i] = pose_stamped.pose.position.x
            path[1, i] = pose_stamped.pose.position.y

       
        # Transform path to body frame
        path = np.dot(F, path)

        self.haptics.process_path(path)
        
        

    def pose_callback(self, msg):
        

        self.num += 1
        if self.num % 6 == 0:
            self.update_landmarks()
            self.num = self.num % 6

        if len(self.landmarks) == 0:
            return
        
        landmark_locations = self.get_landmark_locations()
        #print(landmark_locations)
        body_pos_map, body_look_dir_map = self.get_body_location(msg)
        
        #body_look_dir_map[2] = 0

        dirs_towards_landmarks = []
        for landmark_location in landmark_locations:
            dir_from_pose_2_landmark_map = np.subtract(landmark_location, body_pos_map)
            dirs_towards_landmarks.append(dir_from_pose_2_landmark_map)

        image = self.argus.process(body_look_dir_map, dirs_towards_landmarks)
        #self.haptics.process(body_look_dir_map, dirs_towards_landmarks)
        #self.audio.process(body_pos_map, body_look_dir_map, landmark_locations)

        visual_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.visual_publisher.publish(visual_msg)
        

if __name__ == '__main__':
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')
    print("Landmarks are now available!")
    driver = LandmarkDriver()