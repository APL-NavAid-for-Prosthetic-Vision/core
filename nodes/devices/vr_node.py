#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np
import cv2
import json
#import yaml

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32

# Custom Imports
from core.vr.GridSender import GridSender
from core.get_cfg import *


################################################################################
# Receives image from ROS
# Downsamples an rotates image
# Sends image to VR headset
################################################################################
class VR:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('vr_node', anonymous=True)

        default_json_cfg_file = os.path.join(os.path.dirname(__file__), '../../cfg/vr_cfg.json')

        # ROS Paramters
        self.json_cfg_file = rospy.get_param('~json_cfg_file', default_json_cfg_file) # path to json file containing the configurations for the vr app
        self.oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        self.tcp_port = rospy.get_param('~tcp_port', 11000) # tcp port that will be used to send configurations
        self.udp_port = rospy.get_param('~udp_port', 9997)  # udp port that will be used to stream images

        rospy.INFO("OCULUS IP:", self.oculus_ip_address)
        
        # load json cfg data
        self.json_data = None
        with open(self.json_cfg_file) as json_file:
            self.json_data = json.load(json_file)        

        self.user_cfg = get_user_cfg()
        self.json_output_file = os.path.join(os.path.dirname(self.json_cfg_file), 'vr_cfg_last_run_output.json')

        # GridSender
        self.grid_sender = GridSender(self.oculus_ip_address , self.tcp_port, self.udp_port, self.json_output_file)
        self.update_cfg()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publisher
        self.pub = rospy.Publisher("/visual_node/img_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber("/visual_node/visual", Image, self.callback)

        rospy.Subscriber("/visual_node/width", Int32, self.width_callback)
        rospy.Subscriber("/visual_node/height", Int32, self.height_callback)
        rospy.Subscriber("/visual_node/rotation", Int32, self.rotation_callback)

        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()


    # Generate output json file with current parameters for updating
    # settings on VR device
    def write_output_json(self):
        data = self.json_data
        data['resolution'] = [self.user_cfg["implant"]["height"], self.user_cfg["implant"]["width"]]
        data['grid_rotation'] = self.user_cfg["implant"]["fov_rotation"]
        with open(self.json_output_file, 'w') as outfile:
            json.dump(data, outfile)

    def update_cfg(self):
        # Generate modified json file
        self.write_output_json()
        # Send modified json file to device
        self.grid_sender.send_config()


    def width_callback(self, msg):
        # Set new width
        self.cfg["implant"]["width"] = msg.data
        # Update VR device settings
        self.update_cfg()

    def height_callback(self, msg):
        # Set new width
        self.cfg["implant"]["height"] = msg.data
        # Update VR device settings
        self.update_cfg()

    def rotation_callback(self, msg):
        # Set new rotation
        self.cfg["implant"]["fov_rotation"] = msg.data
        # Update VR device settings
        self.update_cfg()


    # Receive image to display
    def callback(self, msg):
        
        # # Grab implant cfg
        # new_cfg = implant_crop_cfg()
        # if (new_cfg != self.cfg):
        #     self.cfg = new_cfg
        #     self.update_cfg()

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Resize Image
        image = cv2.resize(image, (self.cfg["implant"]["width"], self.cfg["implant"]["height"]), interpolation=cv2.INTER_AREA)
        image = image.astype(np.uint8)

        # Rotate Image
        # image = self.rotate_image(image, self.cfg["implant"]["fov_rotation"])

        # Convert image to byte array
        image = np.flip(image, axis=0)
        image = np.flip(image, axis=1)
        array = image.flatten()

        # Send array to VR headset
        self.grid_sender.send_grid(array)

        # Publish image for debug visualization
        if self.pub.get_num_connections() > 0:
            msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
            self.pub.publish(msg)


    # Rotates an image (angle in degrees) and expands image to avoid cropping
    def rotate_image(self, img, angle):
        img = cv2.warpAffine(img, self.rotation_mat, (self.bound_w, self.bound_h))
        return img        


# main function
if __name__ == '__main__':
    # TODO: why waiting for this service?
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    vr = VR()