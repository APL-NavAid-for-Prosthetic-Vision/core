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
# Note: will display image on left monitor with parameters from second monitor
#       thus, ensure that the second monitor is left
# Note: if assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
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

        # Parameters
        monitors = get_monitors()[-1]
        monitor = monitors
        ntsc_pixel_w = monitor.width
        ntsc_pixel_h = monitor.height
        assert(ntsc_pixel_w == 720 and ntsc_pixel_h == 480)
        ntsc_fov_w = 49.0
        ntsc_fov_h = 38.6
        implant_xoff = self.cfg["implant_xoff"]
        implant_yoff = self.cfg["implant_yoff"]

        # Parameter correction (experimentally determined)
        ntsc_fov_w += -3.93706
        ntsc_fov_h += -10.57838
        implant_xoff += -0.31294
        implant_yoff += -1.37189

        # calculate window size
        self.window_pixel_w = int(np.round(ntsc_pixel_w * (self.cfg["implant_fov_w"] / ntsc_fov_w)))
        self.window_pixel_h = int(np.round(ntsc_pixel_h * (self.cfg["implant_fov_h"] / ntsc_fov_h)))

        # calculate window position
        self.window_pixel_w_offset = int(np.round(implant_xoff * (ntsc_pixel_w / ntsc_fov_w) + (ntsc_pixel_w-self.window_pixel_w) / 2.0))
        self.window_pixel_h_offset = int(np.round(implant_yoff * (ntsc_pixel_h / ntsc_fov_h) + (ntsc_pixel_h-self.window_pixel_h) / 2.0))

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
        rospy.spin()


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
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Resize Image
        image = cv2.resize(image, (self.window_pixel_w, self.window_pixel_h), interpolation=cv2.INTER_NEAREST)
        image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)

        # show image
        cv2.imshow('image', image)
        cv2.moveWindow('image', self.window_pixel_w_offset, self.window_pixel_h_offset)
        cv2.waitKey(1) 


# main function
if __name__ == '__main__':
    argus = Argus()