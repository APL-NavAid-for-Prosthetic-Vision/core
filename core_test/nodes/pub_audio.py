#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math

# ROS Imports
import rospy
from geometry_msgs.msg import Pose
from core_feedback_msgs.msg import Audio


def talker():

    # Initialize Node
    rospy.init_node('pub_audio', anonymous=True)

    # Publisher
    pub = rospy.Publisher("/pub_audio", Audio, queue_size=10)
    msg = Audio()

    # Params
    dist = 2.0
    period = 10.0

    # Loop
    rate = rospy.Rate(10) # 10hz
    while not rospy.is_shutdown():

        # Time in seconds since the program started
        t = time.time()

        # Set point
        msg.location.x = np.sin(t * np.pi * 2 / period) * 2
        msg.location.y = 0.0 #np.cos(t/4 * np.pi * 2 / period) * 4 
        msg.location.z = 0.0  
        msg.text = "Test"

        # Publish message
        pub.publish(msg)
        rate.sleep()


if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass