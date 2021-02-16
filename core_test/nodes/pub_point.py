#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math

# ROS Imports
import rospy
from geometry_msgs.msg import PointStamped


def talker():

    # Initialize Node
    rospy.init_node('pub_point', anonymous=True)

    # Parameters
    audio3D_topic = rospy.get_param('~audio3D_topic', "audio3D_topic")

    # Publisher
    pub = rospy.Publisher(audio3D_topic, PointStamped, queue_size=10)
    msg = PointStamped()

    # Params
    dist = 2.0
    period = 5.0

#define M_TAU (M_PI * 2.0)

    # Loop
    rate = rospy.Rate(10) # 10hz
    while not rospy.is_shutdown():

        # Time in seconds since the program started
        t = time.time()

        # Set point
        msg.point.x = np.sin(t * np.pi * 2 / period) * 2
        msg.point.y = np.cos(t * np.pi * 2 / period) * 2
        msg.point.z = 0.0    

        # Publish message
        pub.publish(msg)
        rate.sleep()


if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass