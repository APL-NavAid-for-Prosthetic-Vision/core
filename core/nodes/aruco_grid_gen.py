#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


def talker():

    # Initialize Node
    rospy.init_node('pub_grid', anonymous=True)

    # Parameters
    vr_topic = rospy.get_param('~vr_topic', "vr_image")

    # Publisher
    pub = rospy.Publisher(vr_topic, Image, queue_size=10)

    # Message
    cv_bridge = CvBridge()
    cv_image = np.zeros((6, 10))
    msg = cv_bridge.cv2_to_imgmsg(cv_image.astype(np.uint8), encoding="mono8")

    # Loop
    rate = rospy.Rate(10) # 10hz
    while not rospy.is_shutdown():

        # Time in seconds since the program started
        t = time.time()
        
        # Loop through width and height to create a grid wave pattern
        width = 10
        height = 6
        for i in range(height):
            for j in range(width):
                #math function to create pattern
                cv_image[i, j] = int(127.5 * math.cos(-t+(i**2+j**2)**(.5))+127.5)

        # Convert image to message
        msg = cv_bridge.cv2_to_imgmsg(cv_image.astype(np.uint8), encoding="mono8")

        # Publish message
        pub.publish(msg)
        rate.sleep()


def aruco_callback(self, msg):
    cv_image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

    cv_image = np.flip(cv_image, axis=0)
    cv_image = np.flip(cv_image, axis=1)
    array = cv_image.flatten()

    self.grid_sender.send_grid(array)


if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass