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
src_dir = os.path.join(os.path.dirname(__file__), '../../../vr/Assets/python_scripts')
sys.path.insert(0, src_dir)
from GridSender import GridSender


################################################################################
# Receives image from ROS
# Downsamples and rotates image
# Displays image on screen for Argus II
################################################################################
class Argus:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('argus_interface', anonymous=True)

        # Parameters
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")

        # Implant Parameters
        implant_yaml = rospy.get_param('~implant_yaml', "file.yaml")
        with open(implant_yaml) as yaml_file:
            self.cfg = yaml.load(yaml_file, Loader=yaml.FullLoader)

        # calculate window size
        monitor = get_monitors()[0]
        ntsc_pixel_w = monitor.width
        ntsc_pixel_h = monitor.height
        ntsc_fov_w = 49.0
        ntsc_fov_h = 38.6
        self.window_pixel_w = int(ntsc_pixel_w * (self.cfg["implant_fov_w"] / ntsc_fov_w))
        self.window_pixel_h = int(ntsc_pixel_h * (self.cfg["implant_fov_h"] / ntsc_fov_h))

        # calculate window position
        self.window_pixel_w_offset = int(self.cfg["implant_xoff"] * (ntsc_pixel_w / ntsc_fov_w) + (ntsc_pixel_w-self.window_pixel_w) / 2.0) 
        self.window_pixel_h_offset = int(self.cfg["implant_yoff"] * (ntsc_pixel_h / ntsc_fov_h) + (ntsc_pixel_h-self.window_pixel_h) / 2.0)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publisher
        self.pub = rospy.Publisher("argus_interface/img_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber(img_in_topic, Image, self.callback)

        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()


    # Receive image to display
    def callback(self, msg):

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Resize Image
        image = cv2.resize(image, (self.window_pixel_w, self.window_pixel_h), interpolation=cv2.INTER_NEAREST)
        image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)

        # plt.imshow(image)
        cv2.imshow('image', image)
        cv2.moveWindow('image', self.window_pixel_w_offset, self.window_pixel_h_offset)
        cv2.waitKey(1) 


# main function
if __name__ == '__main__':
    argus = Argus()