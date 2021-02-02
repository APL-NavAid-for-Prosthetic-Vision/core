#!/usr/bin/env python

# Python Imports
import os
import sys

# ROS Imports
import rospy
from sensor_msgs.msg import Image

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../../vr/Assets/python_scripts')
sys.path.insert(0, src_dir)
from GridSender import GridSender


# def callback(data):
#     print("Hi!")
    

def listener():

    # Start Node
    rospy.init_node('vr_interface', anonymous=True)

    # Parameters
    oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")

    # GridSender
    tcp_port = 11000    #tcp port that will be used to send configurations
    udp_port = 9997     #udp port that will be used to stream images
    json_file_path = os.path.join(os.path.dirname(__file__), '../config/vr.json') #path to json file containing the configurations for the vr app
    grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)

    # Test
    grid_sender.send_test_grid(duration=99999)



    # spin() simply keeps python from exiting until this node is stopped
    rospy.spin()


if __name__ == '__main__':
    listener()