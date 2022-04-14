#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np
import cv2
from screeninfo import get_monitors
#import json
#import yaml

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32

# Local imports
from core.get_cfg import *

################################################################################
# Receives image from ROS
# Downsamples and rotates image
# Displays image on screen for Argus II
# Note: will display image on left monitor with parameters from second monitor
#       thus, ensure that the second monitor is left
# Note: if assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
################################################################################
class ArgusNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('argus_node', anonymous=True)

        # Screen Resolution
        monitors = get_monitors()[-1]
        monitor = monitors
        self.screen_width = monitor.width
        self.screen_height = monitor.height
        if not (self.screen_width == 720 and self.screen_height == 480):
            rospy.WARN(f"ArgusNode: screen resolution for NTSC converter should be 720 x 480, current setting is {monitor.width} x {monitor.height}")

        # Implant Parameters
        self.user_cfg = get_user_cfg()

        self.implant_fov_offset_x = self.user_cfg["implant"]["fov_offset_x"]
        self.implant_fov_offset_y = self.user_cfg["implant"]["fov_offset_y"]

        # default window size for 720 x 480 screen resolution (experimentally determined)
        self.window_width = rospy.get_param('~window_width', 0.3653 * self.screen_width)    
        self.window_height = rospy.get_param('~window_height', 0.2798 * self.screen_height)
        # Note: if assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
        assert (self.window_width <= self.screen_width and self.window_height <= self.screen_height)
        
        self.window_ctr_offset_x = rospy.get_param('~window_ctr_offset_x', 0)
        self.window_ctr_offset_y = rospy.get_param('~window_ctr_offset_y', 0)
        # calculate window position
        self.window_offset_x = int(np.round(self.screen_width - self.window_width) / 2.0) + self.window_ctr_offset_x
        self.window_offset_y = int(np.round(self.screen_height - self.window_height) / 2.0) + self.window_ctr_offset_y

        # initialize output window
        self.image = np.zeros([self.window_height, self.window_width, 3], np.uint8)
        self.window_name = 'argus_image'
        cv2.imshow(self.window_name, self.image)
        cv2.moveWindow(self.window_name, argus.window_offset_x, argus.window_offset_y)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publisher
        self.pub = rospy.Publisher("/argus_node/img_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber("/visual_node/visual", Image, self.image_callback)
        rospy.Subscriber("/visual_node/window_offset_x", Int32, self.window_offset_x_callback)
        rospy.Subscriber("/visual_node/window_offset_y", Int32, self.window_offset_y_callback)
        rospy.Subscriber("/visual_node/window_width", Int32, self.window_width_callback)
        rospy.Subscriber("/visual_node/window_height", Int32, self.window_height_callback)

        # keep python alive
        rospy.spin()


    # Receive image to display
    def window_offset_x_callback(self, msg):
        self.window_offset_x = msg.data
        cv2.moveWindow(self.window_name, argus.window_offset_x, argus.window_offset_y)

    # Receive image to display
    def window_offset_y_callback(self, msg):
        self.window_offset_y = msg.data
        cv2.moveWindow(self.window_name, argus.window_offset_x, argus.window_offset_y)

    # Receive image to display
    def window_width_callback(self, msg):
        self.window_width = msg.data

    # Receive image to display
    def window_height_callback(self, msg):
        self.window_height = msg.data        

    # Receive image to display
    def image_callback(self, msg):

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Resize Image
        image = cv2.resize(image, (self.window_width, self.window_height), interpolation=cv2.INTER_NEAREST)
        self.image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.pub.publish(msg)

        # display image on output window
        cv2.imshow(self.window_name, self.image)
        cv2.waitKey(1)


# main function
if __name__ == '__main__':
    
    argus = ArgusNode()

    # while not rospy.is_shutdown():
    #     if argus.image is not None:
    #         # show image
    #         cv2.imshow('image', argus.image)
    #         cv2.moveWindow('image', argus.window_offset_x, argus.window_offset_y)
    #         cv2.waitKey(1) 

