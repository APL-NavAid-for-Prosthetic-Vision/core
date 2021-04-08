#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math
import matplotlib.pyplot as plt
import sys, os
import yaml

# Custom imports
path = os.path.join(os.path.dirname(__file__), '../')
sys.path.insert(0, path)
from scripts.ImplantCrop import ImplantCrop

# ROS Imports
import rospy
from std_msgs.msg import Bool
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from geometry_msgs.msg import PoseArray
from geometry_msgs.msg import PoseStamped
from cv_bridge import CvBridge
from image_geometry import PinholeCameraModel
from tf import TransformListener

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../')
sys.path.insert(0, src_dir)
from core.scripts.load_implant_cfg import load_implant_cfg

################################################################################
# 1) Checks if each pose is inside image and outside crop
# 2) Publishes valid poses
################################################################################
class InImgOutCrop:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('img_border', anonymous=True)

        # Topics
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") # Camera info topic
        in_topic = rospy.get_param('~in_topic', "in_topic") # input topic
        out_topic = rospy.get_param('~out_topic', "out_topic") # output topic

        # Get camera info, construct camera model, save camera frame
        self.cam_info = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)
        self.cam_model = PinholeCameraModel()
        self.cam_model.fromCameraInfo(self.cam_info)
        self.cam_frame = self.cam_info.header.frame_id

        # Implant Parameters
        self.cfg = load_implant_cfg()
        self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.cam_info.width, 2 * self.cam_info.P[0]))
        self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.cam_info.height, 2 * self.cam_info.P[5]))

        # Construct implant crop class
        self.implant_crop = ImplantCrop(self.cfg)
        self.implant_crop.set_input_image_size(self.cam_info.width, self.cam_info.height)

        # Publishers
        self.pub = rospy.Publisher(out_topic, PoseArray, queue_size=1)

        # Transform Listener
        self.tf = TransformListener()

        # Subscribers
        rospy.Subscriber(in_topic, PoseArray, self.poses_callback)
                
        # Spin
        rospy.spin()

    # Receive query to check if 3D point is in crop fov
    def poses_callback(self, msg):

        # Grab implant cfg
        new_cfg = load_implant_cfg()
        if (new_cfg != self.cfg):
            self.cfg = new_cfg
            self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.cam_info.width, 2 * self.cam_info.P[0]))
            self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.cam_info.height, 2 * self.cam_info.P[5]))
            self.implant_crop.set_cfg(self.cfg)
            self.implant_crop.set_input_image_size(self.cam_info.width, self.cam_info.height)

        # Init
        poses = msg.poses
        header = msg.header
        out_poses = []

        # For each pose
        for p in poses:

            # Transform pose to proper frame
            pose = PoseStamped()
            pose.header = header
            pose.pose = p
            pose = self.tf.transformPose(self.cam_frame, pose)

            # Project pose to pixel space
            pt_cv = np.array([pose.pose.position.x, pose.pose.position.y, pose.pose.position.z])
            uv = self.cam_model.project3dToPixel(pt_cv)

            # Check if pixel is in image but outside crop
            in_crop = self.implant_crop.in_crop(uv[0], uv[1])
            in_img = self.implant_crop.in_img(uv[0], uv[1])

            # Add valid poses to output array
            if in_img and not in_crop:
                out_poses.append(pose.pose)

        # Publish output poses
        out_msg = PoseArray()
        out_msg.poses = out_poses
        out_msg.header = msg.header
        self.pub.publish(out_msg)


# Main function
if __name__ == '__main__':
    try:
        inimg_outcrop = InImgOutCrop()
    except rospy.ROSInterruptException:
        pass