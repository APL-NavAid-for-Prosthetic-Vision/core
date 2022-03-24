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
path = os.path.join(os.path.dirname(__file__), '../../../../../vr/Assets/python_scripts')
sys.path.insert(0, path)
path = os.path.join(os.path.dirname(__file__), '../../cfg/load')
sys.path.insert(0, path)
from GridSender import GridSender
from implant_crop_cfg import implant_crop_cfg


################################################################################
# Receives image from ROS
# Downsamples an rotates image
# Sends image to VR headset
################################################################################
class VR:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('visual_node', anonymous=True)

        # Implant Parameters
        oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        print("OCULUS IP:", oculus_ip_address)
        print("-"*50)
        print("HEY ADAM")
        print("192.168.3.3")
        print("-"*50)
        self.cfg = implant_crop_cfg()

        # Create json file
        self.write_json()

        # GridSender
        tcp_port = 11000    #tcp port that will be used to send configurations
        udp_port = 9997     #udp port that will be used to stream images
        json_file_path = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json') # path to json file containing the configurations for the vr app
        self.grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
        self.grid_sender.send_config()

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


    # Generate modified json file with correct vr display parameters
    def write_json(self):
        base_config = os.path.join(os.path.dirname(__file__), '../../cfg/base_vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.cfg["implant"]["pixel_h"], self.cfg["implant"]["pixel_w"]]
            data['grid_rotation'] = self.cfg["implant"]["rot"]
        cfg = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json')
        with open(cfg, 'w') as outfile:
            json.dump(data, outfile)


    def width_callback(self, msg):
        # Set new width
        self.cfg["implant"]["pixel_w"] = msg.data
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../../cfg/base_vr.json')
        cfg = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.cfg["implant"]["pixel_h"], self.cfg["implant"]["pixel_w"]]
        with open(cfg, 'w') as outfile:
            json.dump(data, outfile)

        # Send modified json file 
        self.grid_sender.send_config()

    def height_callback(self, msg):
        # Set new width
        self.cfg["implant"]["pixel_h"] = msg.data
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../../cfg/base_vr.json')
        cfg = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.cfg["implant"]["pixel_h"], self.cfg["implant"]["pixel_w"]]
        with open(cfg, 'w') as outfile:
            json.dump(data, outfile)
        # Send modified json file 
        self.grid_sender.send_config()

    def rotation_callback(self, msg):
        # Set new rotation
        self.cfg["implant"]["rot"] = msg.data
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../../cfg/base_vr.json')
        cfg = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.cfg["implant"]["pixel_h"], self.cfg["implant"]["pixel_w"]]
            data['grid_rotation'] = self.cfg["implant"]["rot"]
        with open(cfg, 'w') as outfile:
            json.dump(data, outfile)
        # Send modified json file 
        self.grid_sender.send_config()

    def update_json(self):
        # Generate modified json file
        base_config = os.path.join(os.path.dirname(__file__), '../../cfg/base_vr.json')
        cfg = os.path.join(os.path.dirname(__file__), '../../cfg/vr.json')
        with open(base_config) as json_file:
            data = json.load(json_file)
            data['resolution'] = [self.cfg["implant"]["pixel_h"], self.cfg["implant"]["pixel_w"]]
            data['grid_rotation'] = self.cfg["implant"]["rot"]
        with open(cfg, 'w') as outfile:
            json.dump(data, outfile)
        # Send modified json file 
        self.grid_sender.send_config()

    # Receive image to display
    def callback(self, msg):

        
        # Grab implant cfg
        new_cfg = implant_crop_cfg()
        if (new_cfg != self.cfg):
            self.cfg = new_cfg
            self.update_json()

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Resize Image
        image = cv2.resize(image, (self.cfg["implant"]["pixel_w"], self.cfg["implant"]["pixel_h"]), interpolation=cv2.INTER_AREA)
        image = image.astype(np.uint8)

        # Publish image for debug visualization
        msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(msg)

        # Rotate Image
        # image = self.rotate_image(image, self.cfg["implant"]["rot"])

        # Convert image to byte array
        image = np.flip(image, axis=0)
        image = np.flip(image, axis=1)

        
        array = image.flatten()

        # Send array to VR headset
        self.grid_sender.send_grid(array)


    # Rotates an image (angle in degrees) and expands image to avoid cropping
    def rotate_image(self, img, angle):
        img = cv2.warpAffine(img, self.rotation_mat, (self.bound_w, self.bound_h))
        return img        


# main function
if __name__ == '__main__':
    rospy.wait_for_service('/rtabmap/selected_landmarks')
    vr = VR()