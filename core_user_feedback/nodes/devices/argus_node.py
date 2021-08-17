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
src_dir = os.path.join(os.path.dirname(__file__), '../../scripts')
sys.path.insert(0, src_dir)
from load_implant_cfg import load_implant_cfg


################################################################################
# Receives image from ROS
# Downsamples and rotates image
# Displays image on screen for Argus II
# Note: will display image on left monitor with parameters from second monitor
#       thus, ensure that the second monitor is left
# Note: if assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
# The parameter corrections can be calculated using core_user_feedback/scripts/calc_param_corrections.py
################################################################################
class ArgusNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('argus_interface', anonymous=True)

        # Parameters
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")

        # Implant Parameters
        self.cfg = load_implant_cfg()

        # # Parameters
        monitors = get_monitors()[-1]
        monitor = monitors
        self.ntsc_pixel_w = monitor.width
        self.ntsc_pixel_h = monitor.height
        if not (self.ntsc_pixel_w == 720 and self.ntsc_pixel_h == 480):
            print("WARNING: INCORRECT SCREEN RESOLUTION")
        self.ntsc_fov_w = 49.0
        self.ntsc_fov_h = 38.6
        self.implant_xoff = self.cfg["implant_xoff"]
        self.implant_yoff = self.cfg["implant_yoff"]

        # Parameter correction (experimentally determined)
        window_pixel_w_hardcoded = rospy.get_param('~window_pixel_w', np.nan)
        window_pixel_h_hardcoded = rospy.get_param('~window_pixel_h', np.nan)
        window_pixel_w_offset_hardcoded = rospy.get_param('~window_pixel_w_offset', np.nan)
        window_pixel_h_offset_hardcoded = rospy.get_param('~window_pixel_h_offset', np.nan)
        if (np.isnan(window_pixel_w_hardcoded) or
           np.isnan(window_pixel_h_hardcoded) or
           np.isnan(window_pixel_w_offset_hardcoded) or 
           np.isnan(window_pixel_h_offset_hardcoded)):
            # calculate window size
            self.window_pixel_w = int(np.round(self.ntsc_pixel_w * (self.cfg["implant_fov_w"] / self.ntsc_fov_w)))
            self.window_pixel_h = int(np.round(self.ntsc_pixel_h * (self.cfg["implant_fov_h"] / self.ntsc_fov_h)))
            # calculate window position
            self.window_pixel_w_offset = int(np.round(self.implant_xoff * (self.ntsc_pixel_w / self.ntsc_fov_w) + (self.ntsc_pixel_w-self.window_pixel_w) / 2.0))
            self.window_pixel_h_offset = int(np.round(self.implant_yoff * (self.ntsc_pixel_h / self.ntsc_fov_h) + (self.ntsc_pixel_h-self.window_pixel_h) / 2.0))
        else:
            self.window_pixel_w = window_pixel_w_hardcoded
            self.window_pixel_h = window_pixel_h_hardcoded
            self.window_pixel_w_offset = window_pixel_w_offset_hardcoded
            self.window_pixel_h_offset = window_pixel_h_offset_hardcoded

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

    # Receive image to display
    def callback(self, msg):

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Resize Image
        image = cv2.resize(image, (self.window_pixel_w, self.window_pixel_h), interpolation=cv2.INTER_NEAREST)
        self.image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.pub.publish(msg)


# main function
if __name__ == '__main__':
    
    argus = ArgusNode()

    while not rospy.is_shutdown():
        if argus.image is not None:
            # show image
            cv2.imshow('image', argus.image)
            cv2.moveWindow('image', argus.window_pixel_w_offset, argus.window_pixel_h_offset)
            cv2.waitKey(1) 

