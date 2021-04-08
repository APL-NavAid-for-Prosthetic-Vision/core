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
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge
from image_geometry import PinholeCameraModel
from tf import TransformListener

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../')
sys.path.insert(0, src_dir)
from core.scripts.load_implant_cfg import load_implant_cfg

################################################################################
# 1) Crops image for implant based on patient parameters
# 2) Returns whether a 3D point is within the crop fov
################################################################################
class CropImg:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('grid_gen', anonymous=True)

        # Topics
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") # Camera info topic
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic") # Image input topic
        img_out_topic = rospy.get_param('~img_out_topic', "img_out_topic") # Image output topic
        query_in_topic = rospy.get_param('~query_in_topic', "query_in_topic") # Query point topic
        query_out_topic = rospy.get_param('~query_out_topic', "query_out_topic") # Query result topic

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
        self.img_out_pub = rospy.Publisher(img_out_topic, Image, queue_size=1)
        self.query_out_pub = rospy.Publisher(query_out_topic, Bool, queue_size=1)

        # Transform Listener
        self.tf = TransformListener()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Subscribers
        rospy.Subscriber(img_in_topic, Image, self.img_callback, buff_size=7372800)
        rospy.Subscriber(query_in_topic, PointStamped, self.point_callback)
        
        # Spin
        rospy.spin()


    # Receive image from camera
    def img_callback(self, msg):

        # Grab implant cfg
        new_cfg = load_implant_cfg()
        if (new_cfg != self.cfg):
            self.cfg = new_cfg
            self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.cam_info.width, 2 * self.cam_info.P[0]))
            self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.cam_info.height, 2 * self.cam_info.P[5]))
            self.implant_crop.set_cfg(self.cfg)
            self.implant_crop.set_input_image_size(self.cam_info.width, self.cam_info.height)

        # Read in image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Convert to grayscale
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Crop (get region of interest)
        image = self.implant_crop.get_implant_roi(image)

        # Publish Image
        msg = self.cv_bridge.cv2_to_imgmsg(image.astype(np.uint8), encoding="mono8")
        self.img_out_pub.publish(msg)


    # Receive query to check if 3D point is in crop fov
    def point_callback(self, msg):

        # Transform point to camera frame
        msg = self.tf.transformPoint(self.cam_frame, msg)

        # Project point to pixel space
        pt_cv = np.array([msg.point.x, msg.point.y, msg.point.z])
        uv = self.cam_model.project3dToPixel(pt_cv)

        in_crop = self.implant_crop.in_crop(uv[0], uv[1])
        query_out_msg = Bool()
        query_out_msg.data = not in_crop
        self.query_out_pub.publish(query_out_msg)

        # if not in_crop:
        #     print(self.implant_crop.closest_on_crop(uv))


# Main function
if __name__ == '__main__':
    try:
        crop = CropImg()
    except rospy.ROSInterruptException:
        pass