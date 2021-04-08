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
# 1) Checks if point is inside image and outside crop
# 2) If so, lights up boarder pixel closest to point
################################################################################
class ImgBorder:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('img_border', anonymous=True)

        # Topics
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") # Camera info topic
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic") # Image input topic
        img_out_topic = rospy.get_param('~img_out_topic', "img_out_topic") # Image output topic
        point_topic = rospy.get_param('~point_topic', "point_topic") # Query point topic

        # Get camera info, construct camera model, save camera frame
        self.cam_info = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)
        self.cam_model = PinholeCameraModel()
        self.cam_model.fromCameraInfo(self.cam_info)
        self.cam_frame = self.cam_info.header.frame_id

        # Implant Parameters
        self.cfg = load_implant_cfg()
        self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.cam_info.width, 2 * self.cam_info.P[0]))
        self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.cam_info.height, 2 * self.cam_info.P[5]))

        # Blink Rate
        self.blink_rate = rospy.get_param('~blink_rate', 0.25)
        self.init_time = time.time()

        # Construct implant crop class
        self.implant_crop = ImplantCrop(self.cfg)
        self.implant_crop.set_input_image_size(self.cam_info.width, self.cam_info.height)
        self.closest = None

        # Publishers
        self.img_out_pub = rospy.Publisher(img_out_topic, Image, queue_size=1)

        # Transform Listener
        self.tf = TransformListener()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Subscribers
        rospy.Subscriber(img_in_topic, Image, self.img_callback, buff_size=7372800)
        rospy.Subscriber(point_topic, PoseArray, self.point_callback)
        
        # Poses
        self.poses = []
        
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
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Blink
        current_time = time.time() - self.init_time
        if int(current_time/self.blink_rate) % 2:
            blink = False
        else:
            blink = True

        # For each pose
        for p in self.poses:

            # Transform pose to proper frame
            pose = PoseStamped()
            pose.header = self.header
            pose.pose = p
            pose = self.tf.transformPose(self.cam_frame, pose)

            # Project point to pixel space
            pt_cv = np.array([pose.pose.position.x, pose.pose.position.y, pose.pose.position.z])
            uv = self.cam_model.project3dToPixel(pt_cv)

            # Get closest pixel on crop rectangle
            self.closest = self.implant_crop.closest_on_crop(uv)

            # Light up border
            if blink:
                w_scale, h_scale = self.implant_crop.get_image_implant_ratio()
                
                # Top left corner
                if (self.closest[1] == 0 and self.closest[0] == 0):
                    image[self.closest[1]:self.closest[1]+h_scale, 
                        self.closest[0]:self.closest[0]+w_scale] = 255
                # Top right corner
                elif (self.closest[1] == 0 and self.closest[0] == np.shape(image)[1]-1):
                    image[self.closest[1]:self.closest[1]+h_scale, 
                        self.closest[0]-w_scale:] = 255
                # Bottom right corner
                elif (self.closest[1] == np.shape(image)[0]-1 and self.closest[0] == np.shape(image)[1]-1):
                    image[self.closest[1]-h_scale:, 
                        self.closest[0]-w_scale:] = 255
                # Bottom left corner
                elif (self.closest[1] == np.shape(image)[0]-1 and self.closest[0] == 0):
                    image[self.closest[1]-h_scale:, 
                        self.closest[0]:self.closest[0]+w_scale] = 255
                # Top side
                elif (self.closest[1] == 0):
                    image[self.closest[1]:self.closest[1]+h_scale, 
                        int(self.closest[0]-w_scale/2):int(self.closest[0]+w_scale/2)] = 255
                # Right side
                elif (self.closest[0] == np.shape(image)[1]-1):
                    image[int(self.closest[1]-h_scale/2):int(self.closest[1]+h_scale/2), 
                        self.closest[0]-w_scale:] = 255
                # Bottom side
                elif (self.closest[1] == np.shape(image)[0]-1):
                    image[self.closest[1]-h_scale:, 
                        int(self.closest[0]-w_scale/2):int(self.closest[0]+w_scale/2)] = 255
                # Left side
                elif (self.closest[0] == 0):
                    image[int(self.closest[1]-h_scale/2):int(self.closest[1]+h_scale/2), 
                        self.closest[0]:self.closest[0]+w_scale] = 255

        # Publish Image
        msg = self.cv_bridge.cv2_to_imgmsg(image.astype(np.uint8), encoding="mono8")
        self.img_out_pub.publish(msg)


    # Receive query to check if 3D point is in crop fov
    def point_callback(self, msg):

        self.poses = msg.poses
        self.header = msg.header


# Main function
if __name__ == '__main__':
    try:
        crop = ImgBorder()
    except rospy.ROSInterruptException:
        pass