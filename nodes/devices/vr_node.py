#!/usr/bin/env python

# Python Imports
import os

from cv_bridge import CvBridge
import numpy as np
import json
import time

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32
from core.msg import VRCfg

# Custom Imports
from core.vr.GridSender import GridSender
from core.AppCfg import AppCfg



################################################################################
# 1. receives vision feedback images on ROS topic "/feedback/vision"
# 2. resizes image to match implant parameters
# 3. sends image to VR headset
################################################################################
class VRNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('vr_node', anonymous=True)        

        # ROS Paramters
        self.json_output_dir = rospy.get_param('~json_output_dir', os.path.join(os.path.dirname(__file__))) # path to directory for writing json files to communicate with the vr app
        self.oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        self.tcp_port = rospy.get_param('~tcp_port', 11000) # tcp port that will be used to send configurations
        self.udp_port = rospy.get_param('~udp_port', 9997)  # udp port that will be used to stream images
        self.vr_update_rate = rospy.get_param('~vr_update_rate', 100)  # hz

        rospy.loginfo(f"OCULUS IP: {self.oculus_ip_address}")

        # initialize VR settings from ROS parameters
        self.set_cfg_from_ros_params()
        
        # state parameters
        self.initialized = False
        self.last_vr_update_time = 0
        
        # create cfg file for sending parameters to the VR
        self.json_output_file = os.path.join(self.json_output_dir, 'vr_cfg_last_run_output.json')
        self.write_output_json()

        # GridSender
        self.grid_sender = GridSender(self.oculus_ip_address, self.tcp_port, self.udp_port, self.json_output_file)
        self.update_cfg()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publishers
        self.pubVisionDebug = rospy.Publisher("/vr_node/vision_debug", Image, queue_size=1)

        # Subscribers
        rospy.Subscriber("/feedback/vision", Image, self.vision_callback, queue_size=1, buff_size=8*1024*1024)
        rospy.Subscriber("/vr/set_cfg", VRCfg, self.set_cfg_callback, queue_size=1)
        # rospy.Subscriber("/vr_node/width", Int32, self.width_callback)
        # rospy.Subscriber("/vr_node/height", Int32, self.height_callback)
        # rospy.Subscriber("/vr_node/rotation", Int32, self.rotation_callback)


    def set_cfg_from_ros_params(self):
        # load user_cfg from ROS params
        app_cfg = AppCfg()
        user_cfg = app_cfg.get_user_cfg()
        # store cfg parameters
        self.width = user_cfg["vision"]["width"]
        self.height = user_cfg["vision"]["height"]
        self.fov_width = user_cfg["vision"]["fov_width"]
        self.fov_height = user_cfg["vision"]["fov_height"]
        self.rotation = user_cfg["vision"]["rotation"]
        self.display_depth = user_cfg["vr"]["display_depth"]
        self.blur_kernel_size = user_cfg["vr"]["blur_kernel_size"]
        self.blur_interpolation = user_cfg["vr"]["blur_interpolation"]
        self.blur_downsample = user_cfg["vr"]["blur_downsample"]
        self.blur_iterations = user_cfg["vr"]["blur_iterations"]
        self.blur_gamma_correction = user_cfg["vr"]["blur_gamma_correction"]


    # Generate output json file for sending current cfg parameters to the VR device
    def write_output_json(self):
        data = {}
        data['resolution'] = [self.height, self.width]
        data['fov_width'] = self.fov_width
        data['fov_height'] = self.fov_height
        data['grid_rotation'] = self.rotation
        data['depth'] = self.display_depth
        data['blur_kernel_size'] = self.blur_kernel_size
        data['blur_interpolation'] = self.blur_interpolation
        data['blur_downsample'] = self.blur_downsample
        data['blur_iterations'] = self.blur_iterations
        data['blur_gamma_correction'] = self.blur_gamma_correction
    
        with open(self.json_output_file, 'w') as outfile:
            json.dump(data, outfile)


    def update_cfg(self):
        # Generate modified json file
        self.write_output_json()
        # Send modified json file to device
        while not self.initialized:
            try:
                self.grid_sender.send_config()
            except OSError:
                rospy.logerr_once("Failed to send configs to Oculus. \nMaybe it isn't ON or isn't connected. Will keep trying...")
                
                if rospy.is_shutdown():
                    return  # return to quit node if ROS is shutting down
                else:
                    # attempt connection again periodically
                    time.sleep(1.0)
            else:
                self.initialized = True


    # Receive image to display
    def vision_callback(self, msg):

        # limit VR update to specified rate
        msg_time = msg.header.stamp.to_sec()
        if msg_time - self.last_vr_update_time >= 1.0/self.vr_update_rate:
            
            self.last_vr_update_time = msg_time

            # Convert message to CV image
            image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

            # Resize Image
            #image = cv2.resize(image, (self.user_cfg["vision"]["width"], self.user_cfg["vision"]["height"]), interpolation=cv2.INTER_AREA)
            image_uint8 = image.astype(np.uint8)

            # Publish image for debug visualization
            if self.pubVisionDebug.get_num_connections() > 0:            
                #msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
                msg = self.cv_bridge.cv2_to_imgmsg(image_uint8, encoding="mono8")
                self.pubVisionDebug.publish(msg)

            # Convert image to byte array
            image_uint8 = np.flip(image_uint8, axis=0)
            image_uint8 = np.flip(image_uint8, axis=1)
            array = image_uint8.flatten()

            #if array.shape[0] != 60:
            #    rospy.logerr(f"Array shape {array.shape}")

            # Send array to VR headset
            self.grid_sender.send_grid(array)


    def set_cfg_callback(self, msg: VRCfg):
        self.width = msg.width
        self.height = msg.height
        self.fov_width = msg.fov_width
        self.fov_height = msg.fov_height
        self.rotation = msg.rotation
        self.display_depth = msg.display_depth
        self.blur_kernel_size = msg.blur_kernel_size
        self.blur_interpolation = msg.blur_interpolation
        self.blur_downsample = msg.blur_downsample
        self.blur_iterations = msg.blur_iterations
        self.blur_gamma_correction = msg.blur_gamma_correction
        self.update_cfg()


    # def width_callback(self, msg):
    #     # Set new width
    #     self.width = msg.data
    #     # Update VR device settings
    #     self.update_cfg()

    # def height_callback(self, msg):
    #     # Set new width
    #     self.height = msg.data
    #     # Update VR device settings
    #     self.update_cfg()

    # def rotation_callback(self, msg):
    #     # Set new rotation
    #     self.rotation = msg.data
    #     # Update VR device settings
    #     self.update_cfg()


# main function
if __name__ == '__main__':

    vr = VRNode()
    
    # spin() simply keeps python from exiting until this node is stopped
    rospy.spin()