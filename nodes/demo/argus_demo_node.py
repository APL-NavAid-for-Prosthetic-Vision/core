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

from rospy.core import rospyinfo
from std_msgs.msg import UInt8
from std_msgs.msg import Bool
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark
from geometry_msgs.msg import PoseWithCovarianceStamped
from geometry_msgs.msg import Transform
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

import atexit

#Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback/src'))
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback_ros/cfg/load'))
from implant_crop_cfg import implant_crop_cfg

class ArgusDemo:
    def __init__(self):
        
        
        rospy.init_node('argus_demo_node', anonymous=False)
        
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback)
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)
        self.landmarks = []
        self.num = 0
        self.cv_bridge = CvBridge()
        cfg = implant_crop_cfg()
        self.implant_crop = ImplantCrop(cfg)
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
        T_map2landmark = BuildXfm3D(R_map2landmark, t_map2landmark)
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
        T_map2body = BuildXfm3D(R_map2body, t_map2body)

        body_pos_map = T_map2body[:3,3]
        body_look_dir_map = R_map2body.dot(np.array((1,0,0)))
        #body_look_dir_map[2] = 0
        
        dir_from_pose_2_landmark_map = np.subtract(landmark_location_map, body_pos_map)

        def angle_deg(u, v):
            return np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))
        def angle_deg2(u, v):
            dX = v[0] - u[0]
            dY = v[1] - u[1]
            dZ = v[2] - u[2]

            return np.degrees(np.arcsin(dZ / sqrt(dX * dX + dY * dY + dZ * dZ)))
            return np.degrees(np.arctan2(z[2], z[0]))
            return np.degrees(np.arctan2(u[2], u[1]) - np.arctan2(v[2], v[1]))
        
        angle_horiz = angle_deg(body_look_dir_map, dir_from_pose_2_landmark_map)
        angle_vert = angle_deg2(body_look_dir_map, dir_from_pose_2_landmark_map)
        #print(angle_vert)
        
        horiz_fov = 55
        vert_fov = 20
        
        angle_norm_horiz = angle_horiz / horiz_fov
        angle_norm_horiz = min(angle_norm_horiz, 1) if angle_norm_horiz > 0 else max(angle_norm_horiz, -1)

        angle_norm_vert = angle_vert / vert_fov
        angle_norm_vert = min(angle_norm_vert, 1) if angle_norm_vert > 0 else max(angle_norm_vert, -1)
        
        landmark_pixel_x = math.floor(self.implant_crop.implant_w // 2 + (self.implant_crop.implant_w//2 * angle_norm_horiz))
        landmark_pixel_y = math.floor(self.implant_crop.implant_h // 2 - (self.implant_crop.implant_h//2 * angle_norm_vert))

        image = np.zeros((self.implant_crop.implant_h, 
                          self.implant_crop.implant_w), dtype=np.uint8)

        #y = image.shape[0] //2
        
        image[landmark_pixel_y, landmark_pixel_x] = 255
    
        
        visual_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.visual_publisher.publish(visual_msg)

        if angle_horiz <= horiz_fov and angle_horiz >= -horiz_fov:
            print("IN FIELD OF VIEW")
        else:
            print("NOT IN FIELD OF VIEW")

    
        
        


if __name__ == '__main__':
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    ad_node = ArgusDemo()
    