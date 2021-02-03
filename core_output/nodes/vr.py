#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np

# ROS Imports
import rospy
from sensor_msgs.msg import Image

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../../vr/Assets/python_scripts')
sys.path.insert(0, src_dir)
from GridSender import GridSender


class VR:


    def __init__(self):

        # Start Node
        rospy.init_node('vr_interface', anonymous=True)

        # Parameters
        oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        vr_topic = rospy.get_param('~vr_topic', "vr_image")

        # GridSender
        tcp_port = 11000    #tcp port that will be used to send configurations
        udp_port = 9997     #udp port that will be used to stream images
        json_file_path = os.path.join(os.path.dirname(__file__), '../config/vr.json') #path to json file containing the configurations for the vr app
        self.grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
        self.grid_sender.send_config()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Subscriber
        rospy.Subscriber(vr_topic, Image, self.callback)

        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()


    def callback(self, msg):
        cv_image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        cv_image = np.flip(cv_image, axis=0)
        cv_image = np.flip(cv_image, axis=1)
        array = cv_image.flatten()

        self.grid_sender.send_grid(array)
        


if __name__ == '__main__':
    vr = VR()