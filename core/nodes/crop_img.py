#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math
import matplotlib.pyplot as plt
import sys, os

# Custom imports
path = os.path.join(os.path.dirname(__file__), '../')
sys.path.insert(0, path)
from scripts.ImplantCrop import ImplantCrop
from scripts.utility import cv2_smart_rotate

# ROS Imports
import rospy
from std_msgs.msg import Bool
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge
from image_geometry import PinholeCameraModel
from tf import TransformListener

class CropImg:


    def __init__(self):

        # Initialize Node
        rospy.init_node('grid_gen', anonymous=True)

        # Topics
        img_topic = rospy.get_param('~img_topic', "img_topic")
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") 
        vr_topic = rospy.get_param('~vr_topic', "vr_image")
        point_topic = rospy.get_param('~point_topic', "point_topic")
        outside_topic = rospy.get_param('~outside_topic', "outside_topic")

        # Get Camera Info
        cam_info = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)
        self.cam_model = PinholeCameraModel()
        self.cam_model.fromCameraInfo(cam_info)
        self.cam_frame = cam_info.header.frame_id
        self.img_width = cam_info.width
        self.img_height = cam_info.height
        self.got_cam_model = True

        # Implant Parameters
        cfg = {}
        cfg["implant_pixel_w"] = rospy.get_param('~implant_pixel_w', 10)
        cfg["implant_pixel_h"] = rospy.get_param('~implant_pixel_h', 6)
        cfg["implant_fov_w"] = rospy.get_param('~implant_fov_w', 18)
        cfg["implant_fov_h"] = rospy.get_param('~implant_fov_h', 11)
        self.implant_rot = rospy.get_param('~implant_rot', 45)
        cfg["implant_rot"] = self.implant_rot
        cfg["implant_xoff"] = rospy.get_param('~implant_xoff', 0)
        cfg["implant_yoff"] = rospy.get_param('~implant_yoff', 0)
        cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(cam_info.width, 2 * cam_info.P[0]))
        cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(cam_info.height, 2 * cam_info.P[5]))
        self.implant_crop = ImplantCrop(cfg)
        self.implant_crop.set_input_image_size(cam_info.width, cam_info.height)

        # Parameters
        img_topic = rospy.get_param('~img_topic', "img_topic")
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic")
        self.crop_width = rospy.get_param('~crop_width', 300)
        self.crop_height = rospy.get_param('~crop_height', 180)


        # Publisher
        self.pub = rospy.Publisher(vr_topic, Image, queue_size=1)
        self.outside_pub = rospy.Publisher(outside_topic, Bool, queue_size=1)

        # Transform Listener
        self.tf = TransformListener()

        # Subscriber
        rospy.Subscriber(img_topic, Image, self.img_callback, buff_size=7372800)
        rospy.Subscriber(point_topic, PointStamped, self.point_callback)

        # Message
        self.cv_bridge = CvBridge()
        
        # Camera Model
        self.cam_model = PinholeCameraModel()
        self.cam_frame = None

        # Spin
        rospy.spin()


    def img_callback(self, msg):

        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        image = self.implant_crop.get_implant_roi(image)

        # Publish Image
        msg = self.cv_bridge.cv2_to_imgmsg(image.astype(np.uint8), encoding="mono8")
        self.pub.publish(msg)


    def point_callback(self, msg):

        # Transform point to camera frame
        msg = self.tf.transformPoint(self.cam_frame, msg)

        # Project point to pixel space
        pt_cv = np.array([msg.point.x, msg.point.y, msg.point.z])
        uv = self.cam_model.project3dToPixel(pt_cv)

        # Determine crop region
        crop_idx_x_min = int(self.img_width/2-self.crop_width/2)
        crop_idx_y_min = int(self.img_height/2-self.crop_height/2)
        crop_idx_x_max = int(self.img_width/2+self.crop_width/2)
        crop_idx_y_max = int(self.img_height/2+self.crop_height/2)

        # If outside crop region
        if (uv[0] < crop_idx_x_min or uv[0] > crop_idx_x_max or
            uv[1] < crop_idx_y_min or uv[1] > crop_idx_y_max):
            outside_msg = Bool()
            outside_msg.data = True
            print(uv, "True")
            self.outside_pub.publish(outside_msg)
        # If inside crop region
        else:
            outside_msg = Bool()
            outside_msg.data = False
            print(uv, "False")
            self.outside_pub.publish(outside_msg)

if __name__ == '__main__':
    try:
        crop = CropImg()
    except rospy.ROSInterruptException:
        pass