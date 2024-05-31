#!/usr/bin/env python

# Python Imports
import os
import socket
import json
import time
import sys
import time

import numpy as np
from threading import Lock

# ROS Imports
import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from core.msg import VRSettings

# Custom Imports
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
        self.oculus_ip_address = rospy.get_param('~oculus_ip_address', "192.168.0.10")
        self.tcp_port = rospy.get_param('~tcp_port', 11000) # tcp port that will be used to send configurations
        self.udp_port = rospy.get_param('~udp_port', 9997)  # udp port that will be used to stream images
        self.vr_update_rate = rospy.get_param('~vr_update_rate', 10)  # hz

        rospy.loginfo(f"OCULUS IP: {self.oculus_ip_address}")

        # ip validation
        try:
            # check if ip is valid
            socket.inet_aton(self.oculus_ip_address)
        except socket.error:
            rospy.logerr(f"VRNode: CRITICAL ERROR: {self.oculus_ip_address} is an invalid ip address.  --- TERMINATING NODE ---")
            sys.exit(1)
        
        # port validation
        # check if tcp is between the lower and upper limit
        port_lower_limit = 1024
        port_upper_limit = 65535        
        if self.tcp_port < port_lower_limit or self.tcp_port > port_upper_limit:
            rospy.logerr(f"VRNode: CRITICAL ERROR: {self.tcp_port} is an invalid tcp port. It must be between {port_lower_limit} and {port_upper_limit}.  --- TERMINATING NODE ---")
            sys.exit(1)
            
        #check if udp is between the lower and upper limit
        if self.udp_port < port_lower_limit or self.udp_port > port_upper_limit:
            rospy.logerr(f"VRNode: CRITICAL ERROR: {self.udp_port} is an invalid udp port. It must be between {port_lower_limit} and {port_upper_limit}.  --- TERMINATING NODE ---")
            sys.exit(1)

        # Create a UDP socket at client side
        self.UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
             

        # state parameters
        self.initialized = False
        self.initialized_lock = Lock()
        self.last_vr_update_time = 0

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

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publishers
        self.pubVisionDebug = rospy.Publisher("/vr_node/vision_debug", Image, queue_size=1)

        # Subscribers
        rospy.Subscriber("/feedback/vision", Image, self.vision_callback, queue_size=1, buff_size=8*1024*1024)
        rospy.Subscriber("/vr/set_settings", VRSettings, self.set_settings_callback, queue_size=1)


    def set_settings_callback(self, msg: VRSettings):
        '''
        Callback for setting the VR paramters
        '''

        settings_changed = False

        if self.width != msg.width:
            #print(f"  width {self.width} -> {msg.width}")
            self.width = msg.width
            settings_changed = True
        if self.height != msg.height:
            #print(f"  height {self.height} -> {msg.height}")
            self.height = msg.height
            settings_changed = True
        if self.fov_width != msg.fov_width:
            #print(f"  fov_width {self.fov_width} -> {msg.fov_width}")
            self.fov_width = msg.fov_width
            settings_changed = True
        if self.fov_height != msg.fov_height:
            #print(f"  fov_height {self.fov_height} -> {msg.fov_height}")
            self.fov_height = msg.fov_height
            settings_changed = True
        if self.rotation != msg.rotation:
            #print(f"  rotation {self.rotation} -> {msg.rotation}")
            self.rotation = msg.rotation
            settings_changed = True
        if self.display_depth != msg.display_depth:
            #print(f"  display_depth {self.display_depth} -> {msg.display_depth}")
            self.display_depth = msg.display_depth
            settings_changed = True
        if self.blur_kernel_size != msg.blur_kernel_size:
            #print(f"  blur_kernel_size {self.blur_kernel_size} -> {msg.blur_kernel_size}")
            self.blur_kernel_size = msg.blur_kernel_size
            settings_changed = True
        if self.blur_interpolation != msg.blur_interpolation:
            #print(f"  blur_interpolation {self.blur_interpolation} -> {msg.blur_interpolation}")
            self.blur_interpolation = msg.blur_interpolation
            settings_changed = True
        if self.blur_downsample != msg.blur_downsample:
            #print(f"  blur_downsample {self.blur_downsample} -> {msg.blur_downsample}")
            self.blur_downsample = msg.blur_downsample
            settings_changed = True
        if self.blur_iterations != msg.blur_iterations:
            #print(f"  blur_iterations {self.blur_iterations} -> {msg.blur_iterations}")
            self.blur_iterations = msg.blur_iterations
            settings_changed = True
        if self.blur_gamma_correction != msg.blur_gamma_correction:
            #print(f"  blur_gamma_correction {self.blur_gamma_correction} -> {msg.blur_gamma_correction}")
            self.blur_gamma_correction = msg.blur_gamma_correction
            settings_changed = True

        if settings_changed:
            #print("settings changed:")
            self.update_cfg()

        with self.initialized_lock:
            if self.initialized is False:
                rospy.loginfo("VR Initialized")
            self.initialized = True


    def update_cfg(self):
        '''
        Send current VR settings over TCP to Unity App running on VR Device
        '''

        #print("VRNode::update_cfg()")

        connected = False
        last_attempt_time = None
        while not connected:
            
            # Create a tcp socket at client side
            TCPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
            
            try:
                # configure socket timeout
                timeout = 5   # seconds
                TCPClientSocket.settimeout(timeout)

                # connect to Unity server on Oculus Go
                serverSocket = (self.oculus_ip_address, self.tcp_port)
                TCPClientSocket.connect(serverSocket)

                #print(f"VRNode: Connected to {self.ip_address}:{self.tcp_port}")

                # send VR paramters to Unity server on VR device formatted as json data
                bytes_sent = TCPClientSocket.send(bytes(json.dumps(self.get_json_formatted_params()), 'utf-8'))
                
                #print(f"  ... {bytes_sent} bytes sent")

                connected = True

            except socket.timeout:
                rospy.logerr(f"VRNode: ERROR: connection timeout after {timeout} seconds sending configuration to VR device...")

            except socket.error:
                rospy.logerr(f"VRNode: ERROR: socket error sending configuration to VR device")

            finally:
                # close connection
                TCPClientSocket.close()

            if not connected:
                if last_attempt_time is None or rospy.get_time() - last_attempt_time > 5.0:
                    rospy.logerr("Failed to send VR configuration to Oculus. Maybe it isn't ON or isn't connected. Will keep trying...")
                    last_attempt_time = rospy.get_time()
                
                if rospy.is_shutdown():
                    return  # return to quit node if ROS is shutting down
                else:
                    # attempt connection again periodically
                    time.sleep(1.0)

    
    def get_json_formatted_params(self):
        '''
        Format VR settings for json data format used by VR device
        '''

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
        return data


    def vision_callback(self, msg):
        '''
        Callback for sending a new image frame to VR display
        '''

        with self.initialized_lock:
            if not self.initialized:
                #print("VR not initialized")
                return

        # limit VR update to specified rate
        msg_time = msg.header.stamp.to_sec()
        if msg_time - self.last_vr_update_time >= 1.0/self.vr_update_rate:
            
            self.last_vr_update_time = msg_time

            # convert message to CV image
            image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

            # check image size
            if image.shape[0] != self.height or image.shape[1] != self.width:
                rospy.logerr(f"ERROR: Received VR image size {image.shape[1]}x{image.shape[0]} does not match configured size {self.width}x{self.height}")
                return

            # Resize Image
            #image = cv2.resize(image, (self.user_cfg["vision"]["width"], self.user_cfg["vision"]["height"]), interpolation=cv2.INTER_AREA)
            
            # Convert image to byte array
            image_uint8 = image.astype(np.uint8)
            tmp_img = np.flip(image_uint8, axis=0)
            tmp_img = np.flip(tmp_img, axis=1)
            byteArray = bytearray(tmp_img.flatten())
            
            try:
                # Send byte array to server using UDP socket
                serverAddressPort = (self.oculus_ip_address, self.udp_port)        
                self.UDPClientSocket.sendto(byteArray, serverAddressPort)
            except socket.error:
                rospy.logerr("ERROR: problem sending image frame to VR Device over UDP socket")

            # Publish image for debug visualization
            if self.pubVisionDebug.get_num_connections() > 0:            
                #msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
                msg = self.cv_bridge.cv2_to_imgmsg(image_uint8, encoding="mono8")
                self.pubVisionDebug.publish(msg)



    
    ### Legacy Methods ###

    def write_settings_to_json(self):
        '''
        Write VR settings to JSON file
        '''
        with open(self.json_output_file, 'w') as outfile:
            json.dump(self.get_json_formatted_params(), outfile)


    def load_settings_from_json(self, cfg_file_path):
        '''
        Read VR settings from JSON file
        '''

        # check if configuration file exists
        if not os.path.isfile(cfg_file_path):
            rospy.logerr(f"ERROR: cfg_file_path '{cfg_file_path}' does not exist.")
            return None

        # read configurations from json file
        json_data = None
        with open(cfg_file_path) as f:
            try:
                # load data from file
                json_data = json.load(f)

                #check if the resolution's width and height are integers
                height = json_data["resolution"][0]
                width = json_data["resolution"][1]
                if not isinstance(width, int) and width > 0:
                    rospy.logerr(f"VRNode: ERROR: The width configuration should be a integer greater than 0.")
                    return None
                if not isinstance(height, int) and height > 0:
                    rospy.logerr(f"VRNode: ERROR: The height configuration should be a integer greater than 0.")
                    return None
                    
            except json.decoder.JSONDecodeError:
                rospy.logerr(f"ERROR: {self.cfg_file_path} is not a properly formated json file.")
                return None
        
        return json_data



    def send_test_grid(self, duration, grid_type='checkerboard'):
        """
        sends a test "width" by "height" integer array over udp to Unity for a specified duration

        type: 'checkerboard' or 'grid_wave'
        """

        print("send_test_grid() has not yet been updated to work with refactored VRNode class")
    
    #     #send configuration first
    #     self.send_config()
        
    #     #create server address port
    #     serverAddressPort  = (self.ip_address, self.udp_port)
    
    #     #create a UDP socket at client side
    #     UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)

    #     #------------create sample pattern wave pattern------------
    #     height = self.configurations["resolution"][0]
    #     width = self.configurations["resolution"][1]
        
    #     #set beginning time for pattern to start
    #     t = time.time()
    #     t_prev = time.time()
        
    #     print("Sending Test Grid")
        
    #     #keep looping for a certain duration
    #     while duration > t - t_prev:
        
    #         #buffer that will contain an array of bytes
    #         buffer = []
            
    #         #time in seconds since the program started
    #         t = time.time()
            
    #         # create grid pattern
    #         if grid_type == 'checkerboard':
    #             # checkerboard pattern
    #             count = 0
    #             for i in range(height):
    #                 if (width % 2) == 0:
    #                     count += 1
    #                 for j in range(width):
    #                     value = (count % 2) * 255
    #                     count += 1
    #                     #add value to buffer
    #                     buffer.append(int(value))
    #         elif grid_type == 'grid_wave':
    #             # grid wave pattern
    #             for i in range(width):
    #                 for j in range(height):
    #                     #math function to create pattern
    #                     it = i-width/2
    #                     jt = j-height/2
    #                     value = 127.5 * math.cos(-t+(it**2+jt**2)**(.5))+127.5
    #                     #add value to buffer
    #                     buffer.append(int(value))
            
    #         # convert pattern into a byte array
    #         byteArray = bytearray(buffer)
            
    #         # send grid to server using created UDP socket
    #         UDPClientSocket.sendto(byteArray, serverAddressPort)
            
    #         # sleep for a short duration
    #         time.sleep(0.05)
    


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
        print("Main Test has not yet been updated to work with refactored VRNode class")

        # import math
        # oculus_ip_address = "192.168.3.102"
        # tcp_port = 11000    #tcp port that will be used to send configurations
        # udp_port = 9997     #udp port that will be used to stream images
        # json_file_path = os.path.join(os.path.dirname(__file__), '../../cfg/vr_cfg_test.json')  # path to cfg file for vr device

        # # initialize grid sender
        # grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
        
        # grid_type='grid_wave' #'checkerboard'
        # duration = 2

        # with open(json_file_path) as f:
        #     try:
        #         data = json.load(f)
        #         #check if the resolution's width and height are integers
        #         init_height = data["resolution"][0]
        #         init_width = data["resolution"][1]
        #         init_fov_width = data['fov_width']
        #         init_fov_height = data['fov_height']

        #     except json.decoder.JSONDecodeError:
        #         print(f"GridSender: Error: {json_file_path} is not a properly formated json file.")
        #         import sys
        #         sys.exit(1)

        # # confirm/wait for connection to VR 
        # connected = False
        # while not connected:
        #     try:
        #         grid_sender.send_config()
        #     except OSError:
        #         print("Failed to communicate with Oculus. \nMaybe it isn't ON or isn't connected.")
        #         # attempt connection again periodically
        #         time.sleep(1.0)
        #     else:
        #         connected = True


        # while True:

        #     height = init_height
        #     width = init_width

        #     for loop_count in range(3):

        #         print(f"Test Grid Loop {loop_count};   width {width} x height {height}")

        #         # update cfg file
        #         data['resolution'] = [height, width]
        #         data['fov_width'] = init_fov_width + loop_count*10
        #         data['fov_height'] = init_fov_height + loop_count*10
        #         with open(json_file_path, 'w') as outfile:
        #             json.dump(data, outfile)

        #         #send configuration first
        #         grid_sender.send_config()

        #         #set beginning time for pattern to start
        #         t = time.time()
        #         t_prev = time.time()
                
        #         #keep looping for a certain duration
        #         while duration > t - t_prev:
                
        #             #buffer that will contain an array of bytes
        #             buffer = []
                    
        #             #time in seconds since the program started
        #             t = time.time()
                    
        #             # create grid pattern
        #             if grid_type == 'checkerboard':
        #                 # checkerboard pattern
        #                 count = 0
        #                 for i in range(height):
        #                     if (width % 2) == 0:
        #                         count += 1
        #                     for j in range(width):
        #                         value = (count % 2) * 255
        #                         count += 1
        #                         #add value to buffer
        #                         buffer.append(int(value))
        #             elif grid_type == 'grid_wave':
        #                 # grid wave pattern
        #                 for i in range(width):
        #                     for j in range(height):
        #                         #math function to create pattern
        #                         it = i-width/2
        #                         jt = j-height/2
        #                         value = 127.5 * math.cos(-t+(it**2+jt**2)**(.5))+127.5
        #                         #add value to buffer
        #                         buffer.append(int(value))
                    
        #             #print(f"num buffer elements {len(buffer)} should be {height*width} for width {width} x height {height}")
        #             grid_sender.send_grid(buffer)
        #             #print(f"num buffer elements after send_grid is {len(buffer)}")
                    
        #             # sleep for a short duration
        #             time.sleep(0.05)

        #         height = height * 2
        #         width = width * 2