#!/usr/bin/env python

# Python Imports
import os

from cv_bridge import CvBridge
import numpy as np
import json
import time
from threading import Lock

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from core.msg import VRSettings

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
        self.vr_update_rate = rospy.get_param('~vr_update_rate', 10)  # hz

        rospy.loginfo(f"OCULUS IP: {self.oculus_ip_address}")

        # state parameters
        self.initialized = False
        self.initialized_lock = Lock()
        self.last_vr_update_time = 0
        self.json_output_file = os.path.join(self.json_output_dir, 'vr_cfg_interface.json')

        # VR Settings
        self.width = None
        self.height = None
        self.fov_width = None
        self.fov_height = None
        self.rotation = None
        self.display_depth = None
        self.blur_kernel_size = None
        self.blur_interpolation = None
        self.blur_downsample = None
        self.blur_iterations = None
        self.blur_gamma_correction = None

        # initialize VR settings from ROS parameters
        #self.set_cfg_from_ros_params()
        # write cfg file for sending parameters to the VR
        # self.write_output_json()

        # GridSender
        self.grid_sender = GridSender(self.oculus_ip_address, self.tcp_port, self.udp_port, self.json_output_file)
        #self.update_cfg()

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publishers
        self.pubVisionDebug = rospy.Publisher("/vr_node/vision_debug", Image, queue_size=1)

        # Subscribers
        rospy.Subscriber("/feedback/vision", Image, self.vision_callback, queue_size=1, buff_size=8*1024*1024)
        rospy.Subscriber("/vr/set_settings", VRSettings, self.set_settings_callback, queue_size=1)


    def set_settings_callback(self, msg: VRSettings):

        settings_changed = False

        if self.width != msg.width:
            print(f"  width {self.width} -> {msg.width}")
            self.width = msg.width
            settings_changed = True
        if self.height != msg.height:
            print(f"  height {self.height} -> {msg.height}")
            self.height = msg.height
            settings_changed = True
        if self.fov_width != msg.fov_width:
            print(f"  fov_width {self.fov_width} -> {msg.fov_width}")
            self.fov_width = msg.fov_width
            settings_changed = True
        if self.fov_height != msg.fov_height:
            print(f"  fov_height {self.fov_height} -> {msg.fov_height}")
            self.fov_height = msg.fov_height
            settings_changed = True
        if self.rotation != msg.rotation:
            print(f"  rotation {self.rotation} -> {msg.rotation}")
            self.rotation = msg.rotation
            settings_changed = True
        if self.display_depth != msg.display_depth:
            print(f"  display_depth {self.display_depth} -> {msg.display_depth}")
            self.display_depth = msg.display_depth
            settings_changed = True
        if self.blur_kernel_size != msg.blur_kernel_size:
            print(f"  blur_kernel_size {self.blur_kernel_size} -> {msg.blur_kernel_size}")
            self.blur_kernel_size = msg.blur_kernel_size
            settings_changed = True
        if self.blur_interpolation != msg.blur_interpolation:
            print(f"  blur_interpolation {self.blur_interpolation} -> {msg.blur_interpolation}")
            self.blur_interpolation = msg.blur_interpolation
            settings_changed = True
        if self.blur_downsample != msg.blur_downsample:
            print(f"  blur_downsample {self.blur_downsample} -> {msg.blur_downsample}")
            self.blur_downsample = msg.blur_downsample
            settings_changed = True
        if self.blur_iterations != msg.blur_iterations:
            print(f"  blur_iterations {self.blur_iterations} -> {msg.blur_iterations}")
            self.blur_iterations = msg.blur_iterations
            settings_changed = True
        if self.blur_gamma_correction != msg.blur_gamma_correction:
            print(f"  blur_gamma_correction {self.blur_gamma_correction} -> {msg.blur_gamma_correction}")
            self.blur_gamma_correction = msg.blur_gamma_correction
            settings_changed = True

        if settings_changed:
            print("settings changed:")
            self.update_cfg()

        with self.initialized_lock:
            if self.initialized is False:
                rospy.loginfo("VR Initialized")
            self.initialized = True


    # def set_cfg_from_ros_params(self):
    #     # load user_cfg from ROS params
    #     app_cfg = AppCfg()
    #     user_cfg = app_cfg.get_user_cfg()
    #     # store cfg parameters
    #     self.width = user_cfg["vision"]["width"]
    #     self.height = user_cfg["vision"]["height"]
    #     self.fov_width = user_cfg["vision"]["fov_width"]
    #     self.fov_height = user_cfg["vision"]["fov_height"]
    #     self.rotation = user_cfg["vision"]["rotation"]
    #     self.display_depth = user_cfg["vr"]["display_depth"]
    #     self.blur_kernel_size = user_cfg["vr"]["blur_kernel_size"]
    #     self.blur_interpolation = user_cfg["vr"]["blur_interpolation"]
    #     self.blur_downsample = user_cfg["vr"]["blur_downsample"]
    #     self.blur_iterations = user_cfg["vr"]["blur_iterations"]
    #     self.blur_gamma_correction = user_cfg["vr"]["blur_gamma_correction"]


    # Generate output json file for sending current cfg parameters to the VR device
    def write_output_json(self):
        data = {}
        data['resolution'] = [self.height, self.width]
        data['fov_width'] = self.fov_width
        data['fov_height'] = self.fov_height
        data['grid_rotation'] = -self.rotation  # invert rotation direction for VR
        data['depth'] = self.display_depth
        data['blur_kernel_size'] = self.blur_kernel_size
        data['blur_interpolation'] = self.blur_interpolation
        data['blur_downsample'] = self.blur_downsample
        data['blur_iterations'] = self.blur_iterations
        data['blur_gamma_correction'] = self.blur_gamma_correction
    
        with open(self.json_output_file, 'w') as outfile:
            json.dump(data, outfile)


    def update_cfg(self):

        # Generate json file
        self.write_output_json()

        # Send json file to device
        connected = False
        last_time = None
        while not connected:
            try:
                self.grid_sender.send_config()
            except OSError:
                if last_time is None or rospy.get_time() - last_time > 5.0:
                    rospy.logerr_once("Failed to send VR configuration to Oculus. Maybe it isn't ON or isn't connected. Will keep trying...")
                    last_time = rospy.get_time()
                
                if rospy.is_shutdown():
                    return  # return to quit node if ROS is shutting down
                else:
                    # attempt connection again periodically
                    time.sleep(1.0)
            else:
                connected = True


    # Receive image to display
    def vision_callback(self, msg):

        with self.initialized_lock:
            if not self.initialized:
                print("VR not initialized")
                return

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



# main function
if __name__ == '__main__':

    run_test = False

    if not run_test:

        vr = VRNode()        
        # spin() simply keeps python from exiting until this node is stopped
        rospy.spin()



    ### Test Code ###

    # this test dynamically changes the size of the image sending multiple configs to the headset

    else:

        import math
        oculus_ip_address = "192.168.3.102"
        tcp_port = 11000    #tcp port that will be used to send configurations
        udp_port = 9997     #udp port that will be used to stream images
        json_file_path = os.path.join(os.path.dirname(__file__), '../../cfg/vr_cfg_test.json')  # path to cfg file for vr device

        # initialize grid sender
        grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
        
        grid_type='grid_wave' #'checkerboard'
        duration = 2

        with open(json_file_path) as f:
            try:
                data = json.load(f)
                #check if the resolution's width and height are integers
                init_height = data["resolution"][0]
                init_width = data["resolution"][1]
                init_fov_width = data['fov_width']
                init_fov_height = data['fov_height']

            except json.decoder.JSONDecodeError:
                print(f"GridSender: Error: {json_file_path} is not a properly formated json file.")
                import sys
                sys.exit(1)

        # confirm/wait for connection to VR 
        connected = False
        while not connected:
            try:
                grid_sender.send_config()
            except OSError:
                print("Failed to communicate with Oculus. \nMaybe it isn't ON or isn't connected.")
                # attempt connection again periodically
                time.sleep(1.0)
            else:
                connected = True


        while True:

            height = init_height
            width = init_width

            for loop_count in range(3):

                print(f"Test Grid Loop {loop_count};   width {width} x height {height}")

                # update cfg file
                data['resolution'] = [height, width]
                data['fov_width'] = init_fov_width + loop_count*10
                data['fov_height'] = init_fov_height + loop_count*10
                with open(json_file_path, 'w') as outfile:
                    json.dump(data, outfile)

                #send configuration first
                grid_sender.send_config()

                #set beginning time for pattern to start
                t = time.time()
                t_prev = time.time()
                
                #keep looping for a certain duration
                while duration > t - t_prev:
                
                    #buffer that will contain an array of bytes
                    buffer = []
                    
                    #time in seconds since the program started
                    t = time.time()
                    
                    # create grid pattern
                    if grid_type == 'checkerboard':
                        # checkerboard pattern
                        count = 0
                        for i in range(height):
                            if (width % 2) == 0:
                                count += 1
                            for j in range(width):
                                value = (count % 2) * 255
                                count += 1
                                #add value to buffer
                                buffer.append(int(value))
                    elif grid_type == 'grid_wave':
                        # grid wave pattern
                        for i in range(width):
                            for j in range(height):
                                #math function to create pattern
                                it = i-width/2
                                jt = j-height/2
                                value = 127.5 * math.cos(-t+(it**2+jt**2)**(.5))+127.5
                                #add value to buffer
                                buffer.append(int(value))
                    
                    #print(f"num buffer elements {len(buffer)} should be {height*width} for width {width} x height {height}")
                    grid_sender.send_grid(buffer)
                    #print(f"num buffer elements after send_grid is {len(buffer)}")
                    
                    # sleep for a short duration
                    time.sleep(0.05)

                height = height * 2
                width = width * 2