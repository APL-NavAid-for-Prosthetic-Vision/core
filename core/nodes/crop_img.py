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
        print("HHHHHHHHHHHHHHHHHHHHHHHIIIIIIIIIIIIIIIIIIIIIIIIII")
        msg = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)
        print(msg)

        # Implant Parameters
        cfg = {}
        cfg["implant_pixel_w"] = rospy.get_param('~implant_pixel_w', 10)
        cfg["implant_pixel_h"] = rospy.get_param('~implant_pixel_h', 6)
        cfg["implant_fov_w"] = rospy.get_param('~implant_fov_w', 18)
        cfg["implant_fov_h"] = rospy.get_param('~implant_fov_h', 11)
        cfg["implant_rot"] = rospy.get_param('~implant_rot', 45)
        cfg["implant_xoff"] = rospy.get_param('~implant_xoff', 0)
        cfg["implant_yoff"] = rospy.get_param('~implant_yoff', 0)
        cfg["image_fov_w"] = 66.4
        cfg["image_fov_h"] = 49.4
        implant_crop = ImplantCrop(cfg)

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
        rospy.Subscriber(cam_info_topic, CameraInfo, self.cam_info_callback)
        rospy.Subscriber(point_topic, PointStamped, self.point_callback)

        # Message
        self.cv_bridge = CvBridge()
        
        # Camera Model
        self.cam_model = PinholeCameraModel()
        self.cam_frame = None
        self.got_cam_model = False

        # Spin
        rospy.spin()


    def img_callback(self, msg):

        # Image height / width
        img_width = msg.width
        img_height = msg.height
        if (self.crop_height > img_height):
            print("ERROR: crop_height > img_height (" + str(self.crop_height) + " > " + str(img_height) + ")")
            return
        if (self.crop_height < 0):
            print("ERROR: crop_height < 0 (" + str(self.crop_height) + " < 0)")
            return
        if (self.crop_width > img_width):
            print("ERROR: crop_width > img_width (" + str(self.crop_width) + " > " + str(img_width) + ")")
            return
        if (self.crop_width < 0):
            print("ERROR: crop_width < 0 (" + str(self.crop_width) + " < 0)")
            return

        # Convert Image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Crop Image
        crop_idx_x = int(img_width/2-self.crop_width/2)
        crop_idx_y = int(img_height/2-self.crop_height/2)
        image = image[crop_idx_y:crop_idx_y+self.crop_height, 
                      crop_idx_x:crop_idx_x+self.crop_width]

        # Resize Image
        image = cv2.resize(image, (10, 6), interpolation=cv2.INTER_AREA)

        plt.imshow(image, cmap='gray')
        plt.show()

        # # Publish Image
        # msg = self.cv_bridge.cv2_to_imgmsg(image.astype(np.uint8), encoding="mono8")
        # self.pub.publish(msg)

    def cam_info_callback(self, msg):
        if not self.got_cam_model:
            self.cam_model.fromCameraInfo(msg)
            self.cam_frame = msg.header.frame_id
            self.img_width = msg.width
            self.img_height = msg.height
            self.got_cam_model = True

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