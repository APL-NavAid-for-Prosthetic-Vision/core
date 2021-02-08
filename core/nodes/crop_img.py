#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import time
import math

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge

class CropImg:


    def __init__(self):

        # Initialize Node
        rospy.init_node('grid_gen', anonymous=True)

        # Parameters
        img_topic = rospy.get_param('~img_topic', "img_topic")
        self.crop_width = rospy.get_param('~crop_width', 300)
        self.crop_height = rospy.get_param('~crop_height', 180)
        vr_topic = rospy.get_param('~vr_topic', "vr_image")

        # Publisher
        self.pub = rospy.Publisher(vr_topic, Image, queue_size=10)

        # # Subscriber
        rospy.Subscriber(img_topic, Image, self.img_callback)

        # Message
        self.cv_bridge = CvBridge()
        
        # Spin
        rospy.spin()

    def img_callback(self, msg):

        # Image height / width
        img_width = msg.width
        img_height = msg.height
        if (self.crop_height > img_height):
            print("ERROR: crop_height > img_height (" + str(self.crop_height) + " > " + str(img_height) + ")")
            return
        if (self.crop_height < 0):
            print("ERROR: crop_height < 0 (" + str(self.crop_height) + " < 0)")
            return
        if (self.crop_width > img_width):
            print("ERROR: crop_width > img_width (" + str(self.crop_width) + " > " + str(img_width) + ")")
            return
        if (self.crop_width < 0):
            print("ERROR: crop_width < 0 (" + str(self.crop_width) + " < 0)")
            return

        # Convert Image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Crop Image
        crop_idx_x = int(img_width/2-self.crop_width/2)
        crop_idx_y = int(img_height/2-self.crop_height/2)
        image = image[crop_idx_y:crop_idx_y+self.crop_height, 
                      crop_idx_x:crop_idx_x+self.crop_width]

        # Resize Image
        image = cv2.resize(image, (10, 6), interpolation=cv2.INTER_AREA)

        # Publish Image
        msg = self.cv_bridge.cv2_to_imgmsg(image.astype(np.uint8), encoding="mono8")
        self.pub.publish(msg)


if __name__ == '__main__':
    try:
        crop = CropImg()
    except rospy.ROSInterruptException:
        pass