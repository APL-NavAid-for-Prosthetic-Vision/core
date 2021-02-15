#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np
import cv2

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

        # Publisher
        self.pub = rospy.Publisher("/vr_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber(vr_topic, Image, self.callback)

        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()


    def callback(self, msg):
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Resize Image
        image = cv2.resize(image, (10, 6), interpolation=cv2.INTER_AREA)
        image = self.cv2_smart_rotate(image, 45)
        image = image.astype(np.uint8)

        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)

        print(image)
        image = np.flip(image, axis=0)
        image = np.flip(image, axis=1)
        print(image)
        array = image.flatten()
        print(array)
        array[array == 0] = 255

        self.grid_sender.send_grid(array)

    def cv2_smart_rotate(self, mat, angle):
        """
        Rotates an image (angle in degrees) and expands image to avoid cropping
        """

        height, width = mat.shape[:2] # image shape has 3 dimensions
        image_center = (width/2, height/2) # getRotationMatrix2D needs coordinates in reverse order (width, height) compared to shape

        rotation_mat = cv2.getRotationMatrix2D(image_center, angle, 1.)

        # rotation calculates the cos and sin, taking absolutes of those.
        abs_cos = abs(rotation_mat[0,0]) 
        abs_sin = abs(rotation_mat[0,1])

        # find the new width and height bounds
        bound_w = int(height * abs_sin + width * abs_cos)
        bound_h = int(height * abs_cos + width * abs_sin)

        # subtract old image center (bringing image back to origo) and adding the new image center coordinates
        rotation_mat[0, 2] += bound_w/2 - image_center[0]
        rotation_mat[1, 2] += bound_h/2 - image_center[1]

        # rotate image with the new bounds and translated rotation matrix
        rotated_mat = cv2.warpAffine(mat, rotation_mat, (bound_w, bound_h))
        return rotated_mat        


if __name__ == '__main__':
    vr = VR()