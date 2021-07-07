#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np
import cv2
import json
import yaml
from screeninfo import get_monitors

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../')
sys.path.insert(0, src_dir)
from core.scripts.load_implant_cfg import load_implant_cfg


################################################################################
# Receives image from ROS
# Downsamples and rotates image
# Displays image on screen for Argus II
# Note: will display image on left monitor with parameters from second monitor
#       thus, ensure that the second monitor is left
# Note: if assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
# The parameter corrections can be calculated using core_output/scripts/calc_param_corrections.py
################################################################################
class Argus:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('argus_interface', anonymous=True)

        # Parameters
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")

        # Implant Parameters
        self.cfg = load_implant_cfg()

        # # Parameters
        # print(get_monitors())
        monitors = get_monitors()[-1]
        monitor = monitors
        self.ntsc_pixel_w = monitor.width
        self.ntsc_pixel_h = monitor.height

        # self.ntsc_pixel_w = 720
        # self.ntsc_pixel_h = 480

        # assert(self.ntsc_pixel_w == 720 and self.ntsc_pixel_h == 480)
        self.ntsc_fov_w = 49.0
        self.ntsc_fov_h = 38.6
        self.implant_xoff = self.cfg["implant_xoff"]
        self.implant_yoff = self.cfg["implant_yoff"]

        # Parameter correction (experimentally determined)
        ntsc_fov_w_correction = rospy.get_param('~ntsc_fov_w_correction', 0.953)#-3.93706)
        ntsc_fov_h_correction = rospy.get_param('~ntsc_fov_h_correction', 0.673)#-10.57838)
        implant_xoff_correction = rospy.get_param('~implant_xoff_correction', -0.416)#-0.31294)
        implant_yoff_correction = rospy.get_param('~implant_yoff_correction', -2.29)#-1.37189)
        self.ntsc_fov_w += ntsc_fov_w_correction
        self.ntsc_fov_h += ntsc_fov_h_correction
        self.implant_xoff += implant_xoff_correction
        self.implant_yoff += implant_yoff_correction
        self.window_parameters()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publisher
        self.pub = rospy.Publisher("argus_interface/img_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber(img_in_topic, Image, self.callback)
        rospy.Subscriber("/window_xoff", Int32, self.xoff_callback)
        rospy.Subscriber("/window_yoff", Int32, self.yoff_callback)
        rospy.Subscriber("/window_width", Int32, self.width_callback)
        rospy.Subscriber("/window_height", Int32, self.height_callback)

        # spin() simply keeps python from exiting until this node is stopped
        # rospy.spin()
        self.image = None


    # Receive image to display
    def xoff_callback(self, msg):
        self.window_pixel_w_offset = msg.data

    # Receive image to display
    def yoff_callback(self, msg):
        self.window_pixel_h_offset = msg.data

    # Receive image to display
    def width_callback(self, msg):
        self.window_pixel_w = msg.data

    # Receive image to display
    def height_callback(self, msg):
        self.window_pixel_h = msg.data        


    def window_parameters(self):

        # calculate window size
        self.window_pixel_w = int(np.round(self.ntsc_pixel_w * (self.cfg["implant_fov_w"] / self.ntsc_fov_w)))
        self.window_pixel_h = int(np.round(self.ntsc_pixel_h * (self.cfg["implant_fov_h"] / self.ntsc_fov_h)))

        # calculate window position
        self.window_pixel_w_offset = int(np.round(self.implant_xoff * (self.ntsc_pixel_w / self.ntsc_fov_w) + (self.ntsc_pixel_w-self.window_pixel_w) / 2.0))
        self.window_pixel_h_offset = int(np.round(self.implant_yoff * (self.ntsc_pixel_h / self.ntsc_fov_h) + (self.ntsc_pixel_h-self.window_pixel_h) / 2.0))

        # hardcode instead
        self.window_pixel_w = 258
        self.window_pixel_h = 132
        self.window_pixel_w_offset = 225
        self.window_pixel_h_offset = 146


    # Receive image to display
    def callback(self, msg):

        # Grab implant cfg
        new_cfg = load_implant_cfg()
        if (new_cfg != self.cfg):
            self.cfg = new_cfg
            self.window_parameters()

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Resize Image
        image = cv2.resize(image, (self.window_pixel_w, self.window_pixel_h), interpolation=cv2.INTER_NEAREST)
        self.image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)


# main function
if __name__ == '__main__':
    
    argus = Argus()

    while not rospy.is_shutdown():
        if argus.image is not None:
            # show image
            cv2.imshow('image', argus.image)
            cv2.moveWindow('image', argus.window_pixel_w_offset, argus.window_pixel_h_offset)
            cv2.waitKey(1) 

