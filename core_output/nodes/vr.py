#!/usr/bin/env python

# Python Imports
import os
import sys
from cv_bridge import CvBridge
import numpy as np
import cv2
import json
import yaml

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
# Downsamples an rotates image
# Sends image to VR headset
################################################################################
class VR:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('vr_interface', anonymous=True)

        # Parameters
        oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")
        width_topic = rospy.get_param('~width_topic', "width_topic")
        height_topic = rospy.get_param('~height_topic', "height_topic")
        rotation_topic = rospy.get_param('~rotation_topic', "rotation_topic")

        # Implant Parameters
        implant_yaml = rospy.get_param('~implant_yaml', "file.yaml")
        with open(implant_yaml) as yaml_file:
            self.cfg = yaml.load(yaml_file, Loader=yaml.FullLoader)

        # Calculate rotation parameters
        self.calc_rotation()

        # Create json file
        self.write_json()

        # GridSender
        tcp_port = 11000    #tcp port that will be used to send configurations
        udp_port = 9997     #udp port that will be used to stream images
        json_file_path = os.path.join(os.path.dirname(__file__), '../config/vr.json') # path to json file containing the configurations for the vr app
        self.grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
        self.grid_sender.send_config()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publisher
        self.pub = rospy.Publisher("vr_interface/img_debug", Image, queue_size=1)

        # Subscriber
        rospy.Subscriber(img_in_topic, Image, self.callback)
        rospy.Subscriber(width_topic, Int32, self.width_callback)
        rospy.Subscriber(height_topic, Int32, self.height_callback)
        rospy.Subscriber(rotation_topic, Int32, self.rotation_callback)

        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()


    # Generate modified json file with correct vr display parameters
    def write_json(self):
        base_config = os.path.join(os.path.dirname(__file__), '../config/base_vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.bound_h, self.bound_w]
        config = os.path.join(os.path.dirname(__file__), '../config/vr.json')
        with open(config, 'w') as outfile:
            json.dump(data, outfile)


    def width_callback(self, msg):
        # Set new width
        self.cfg["implant_pixel_w"] = msg.data
        # Calculate new rotation
        self.calc_rotation()
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../config/base_vr.json')
        config = os.path.join(os.path.dirname(__file__), '../config/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.bound_h, self.bound_w]
        with open(config, 'w') as outfile:
            json.dump(data, outfile)

        # Send modified json file 
        self.grid_sender.send_config()

    def height_callback(self, msg):
        # Set new width
        self.cfg["implant_pixel_h"] = msg.data
        # Calculate new rotation
        self.calc_rotation()
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../config/base_vr.json')
        config = os.path.join(os.path.dirname(__file__), '../config/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.bound_h, self.bound_w]
        with open(config, 'w') as outfile:
            json.dump(data, outfile)
        # Send modified json file 
        self.grid_sender.send_config()

    def rotation_callback(self, msg):
        # Set new rotation
        self.cfg["implant_rot"] = msg.data
        # Calculate new rotation
        self.calc_rotation()
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../config/base_vr.json')
        config = os.path.join(os.path.dirname(__file__), '../config/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.bound_h, self.bound_w]
        with open(config, 'w') as outfile:
            json.dump(data, outfile)
        # Send modified json file 
        self.grid_sender.send_config()

    # Receive image to display
    def callback(self, msg):

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")

        # Resize Image
        image = cv2.resize(image, (self.cfg["implant_pixel_w"], self.cfg["implant_pixel_h"]), interpolation=cv2.INTER_AREA)
        image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)

        # Rotate Image
        image = self.rotate_image(image, self.cfg["implant_rot"])

        # Convert image to byte array
        image = np.flip(image, axis=0)
        image = np.flip(image, axis=1)
        array = image.flatten()

        # Send array to VR headset
        self.grid_sender.send_grid(array)


    # Calculate parameters for rotation without cropping pixels out
    def calc_rotation(self):
        height = self.cfg["implant_pixel_h"]
        width = self.cfg["implant_pixel_w"]
        angle = self.cfg["implant_rot"]
        image_center = (self.cfg["implant_pixel_w"]/2, self.cfg["implant_pixel_h"]/2)
        self.rotation_mat = cv2.getRotationMatrix2D(image_center, self.cfg["implant_rot"], 1.)
        abs_cos = abs(self.rotation_mat[0,0]) 
        abs_sin = abs(self.rotation_mat[0,1])
        self.bound_w = int(self.cfg["implant_pixel_h"] * abs_sin + self.cfg["implant_pixel_w"] * abs_cos)
        self.bound_h = int(self.cfg["implant_pixel_h"] * abs_cos + self.cfg["implant_pixel_w"] * abs_sin)
        self.rotation_mat[0, 2] += self.bound_w/2 - image_center[0]
        self.rotation_mat[1, 2] += self.bound_h/2 - image_center[1]


    # Rotates an image (angle in degrees) and expands image to avoid cropping
    def rotate_image(self, img, angle):
        img = cv2.warpAffine(img, self.rotation_mat, (self.bound_w, self.bound_h))
        return img        


# main function
if __name__ == '__main__':
    vr = VR()