#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math

# ROS Imports
import rospy
from geometry_msgs.msg import PoseArray
from geometry_msgs.msg import Pose


def talker():

    # Initialize Node
    rospy.init_node('pub_point', anonymous=True)

    # Parameters
    audio3D_topic = rospy.get_param('~audio3D_topic', "audio3D_topic")

    # Publisher
    pub = rospy.Publisher(audio3D_topic, PoseArray, queue_size=10)
    msg = PoseArray()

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
        pose = Pose()
        pose.position.x = 0 #np.sin(t * np.pi * 2 / period) * 2
        pose.position.y = np.cos(t/4 * np.pi * 2 / period) * 4 
        pose.position.z = 0.0  
        pose.orientation.x = 0 
        pose.orientation.y = 0 
        pose.orientation.z = 0 
        pose.orientation.w = 1 
        msg.poses.clear()
        msg.poses.append(pose) 
        msg.header.frame_id = "audio_frame"

        # Publish message
        pub.publish(msg)
        rate.sleep()


if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass