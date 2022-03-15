#!/usr/bin/env python

# Python Imports


import os
import sys
import numpy as np
import math
from genpy import Time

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
from nav_msgs.msg import Odometry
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
        
        rospy.init_node('landmark_driver_node', anonymous=False)
        self.cv_bridge = CvBridge()
        self.listener = tf.TransformListener()
        
        cfg = implant_crop_cfg()
        self.implant_crop = ImplantCrop(cfg) 

        self.argus = ArgusLandmark(self.implant_crop)
        self.haptics = HapticLandmark()
        #self.audio = AudioLandmark()

        self.landmarks = []
        self.landmark_locations = []    # list of landmark locations in map coordinates
        self.num_mapping_callback = 0
        self.odom_update_rate = 20
        self.last_odom_update_time = 0
        self.mapping_updated = False
        
        # matrices for tracking map pose (initialize to identity)
        self.T_map2body = np.eye(4)            # current map pose estimate (including updates from odometry)
        self.T_map2body_mapping = np.eye(4)    # map pose from last mapping update
        self.T_body2odom_mapping = np.eye(4)   # odometry pose from last mapping update

        # ROS subscribers
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.mapping_callback)
        rospy.Subscriber("/t265/odom/sample", Odometry, self.odom_callback)
        #rospy.Subscriber("/republish/0_rrt_pre_smooth", NavPath, self.path_callback)
        
        # ROS publishers
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)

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
        self.update_landmark_locations()
        #print(landmark_locations)  
        return


    def update_landmark_locations(self):
        
        self.landmark_locations = []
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
            T_map2landmark = BuildXfm3D(R_map2landmark[:3,:3], t_map2landmark)
            landmark_location_map = T_map2landmark[:3,3]

            self.landmark_locations.append(landmark_location_map)


    def get_body_location(self, Tnew2body):
        """
        Get body position and look direction in new coordinate frame
        where look direction is along the x-axis in the body frame
        """

        # extract translation
        body_pos = Tnew2body[:3,3]
        body_look_dir = Tnew2body[:3,:3].dot(np.array((1,0,0)))

        return body_pos, body_look_dir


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
        

    def mapping_callback(self, msg):
        
        # Map pose
        # save pose for mapping update
        t_map2body_mapping = [
            msg.pose.pose.position.x,
            msg.pose.pose.position.y,
            msg.pose.pose.position.z
        ]
        q_map2body_mapping = [
            msg.pose.pose.orientation.x,
            msg.pose.pose.orientation.y,
            msg.pose.pose.orientation.z,
            msg.pose.pose.orientation.w
        ]
        R_map2body_mapping = tf.transformations.quaternion_matrix(q_map2body_mapping)
        self.T_map2body_mapping = BuildXfm3D(R_map2body_mapping[:3,:3], t_map2body_mapping)
        self.mapping_updated = True

        # update current map pose estimate
        self.T_map2body = self.T_map2body_mapping

        # Landmarks
        self.num_mapping_callback += 1
        if self.num_mapping_callback % 6 == 0:
            # update landmark postions and selected landmark
            self.update_landmarks()
            self.num_mapping_callback = self.num_mapping_callback % 6

        # update user feedback for updated map and landmark positions
        self.update_user_feedback()

    
    def odom_callback(self, msg):
        
        # save odometry corresponding to last pose
        if self.mapping_updated:
            #self.odom_of_last_pose_msg = msg
            t_odom2body_mapping = [
                msg.pose.pose.position.x,
                msg.pose.pose.position.y,
                msg.pose.pose.position.z
            ]
            q_odom2body_mapping = [
                msg.pose.pose.orientation.x,
                msg.pose.pose.orientation.y,
                msg.pose.pose.orientation.z,
                msg.pose.pose.orientation.w
            ]
            R_odom2body_mapping = tf.transformations.quaternion_matrix(q_odom2body_mapping)
            T_odom2body_mapping = BuildXfm3D(R_odom2body_mapping[:3,:3], t_odom2body_mapping)
            self.T_body2odom_mapping = InverseXfm3D(T_odom2body_mapping)
            self.mapping_updated = False
        
        current_time = time.time()
        
        # update map pose from odometry at the set odometry rate
        if current_time - self.last_odom_update_time > 1/self.odom_update_rate:
            self.last_odom_update_time = current_time

            t_odom2body = [
                msg.pose.pose.position.x,
                msg.pose.pose.position.y,
                msg.pose.pose.position.z
            ]
            q_odom2body = [
                msg.pose.pose.orientation.x,
                msg.pose.pose.orientation.y,
                msg.pose.pose.orientation.z,
                msg.pose.pose.orientation.w
            ]
            R_odom2body = tf.transformations.quaternion_matrix(q_odom2body)
            T_odom2body = BuildXfm3D(R_odom2body[:3,:3], t_odom2body)        

            # use odometry to compute change in pose since the last mapping update
            # and apply the change in pose to update the current map pose estimate
            T_delta = T_odom2body * self.T_body2odom_mapping
            self.T_map2body = T_delta * self.T_map2body_mapping

            # update user feedback for updated map and landmark positions
            self.update_user_feedback()


    def update_user_feedback(self):
        """
        Output landmark-based user feedback
        """

        body_pos_map, body_look_dir_map = self.get_body_location(self.T_map2body)
        
        #body_look_dir_map[2] = 0

        dirs_towards_landmarks = []
        for landmark_location in self.landmark_locations:
            dir_from_pose_2_landmark_map = np.subtract(landmark_location, body_pos_map)
            dirs_towards_landmarks.append(dir_from_pose_2_landmark_map)

        if len(dirs_towards_landmarks) > 0:
            print(f"landmark: {self.landmarks[0].landmarkId}  landmark_dir{dirs_towards_landmarks[0]}")
        else:
            print(f"landmark: none")

        image = self.argus.process(body_look_dir_map, dirs_towards_landmarks)
        self.haptics.process(body_look_dir_map, dirs_towards_landmarks)
        #self.audio.process(body_pos_map, body_look_dir_map, landmark_locations)

        visual_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.visual_publisher.publish(visual_msg)


if __name__ == '__main__':
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')
    print("Landmarks are now available!")
    driver = LandmarkDriver()