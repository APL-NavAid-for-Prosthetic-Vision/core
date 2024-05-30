import socket
import json
import math
import time
import sys
import os
import time
#import random

import rospy


class GridSender:
    '''
    VR Interface class used by VR Node
    '''

    #Initializes the GridSender object
    def __init__(self, ip_address, tcp_port, udp_port, cfg_file_path):

        # check if configuration file exists
        if os.path.isfile(cfg_file_path):
            #set file path
            self.cfg_file_path = cfg_file_path
        else:
            rospy.logerr(f"GridSender: CRITICAL ERROR: cfg_file_path '{cfg_file_path}' does not exist.  --- TERMINATING NODE ---")
            sys.exit(1)

        # ip validation
        try:
            #check if ip is valid
            socket.inet_aton(ip_address)
            #assign ip
            self.ip_address = ip_address
        except socket.error:
            rospy.logerr(f"GridSender: CRITICAL ERROR: {ip_address} is an invalid ip address.  --- TERMINATING NODE ---")
            sys.exit(1)
        # port validation
        port_lower_limit = 1024
        port_upper_limit = 65535
        
        #check if tcp is between the lower and upper limit
        if port_lower_limit <= tcp_port and tcp_port <= port_upper_limit:
            self.tcp_port = tcp_port
        else:
            rospy.logerr(f"GridSender: CRITICAL ERROR: {tcp_port} is an invalid tcp port. It must be between {port_lower_limit} and {port_upper_limit}.  --- TERMINATING NODE ---")
            sys.exit(1)
            
        #check if udp is between the lower and upper limit
        if port_lower_limit <= udp_port and udp_port <= port_upper_limit:
            self.udp_port = udp_port
        else:
            rospy.logerr(f"GridSender: CRITICAL ERROR: {udp_port} is an invalid udp port. It must be between {port_lower_limit} and {port_upper_limit}.  --- TERMINATING NODE ---")
            sys.exit(1)

        # Create a UDP socket at client side
        self.UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
             
        #self.grid_counter = 0
        
    #sends json configurations from the json file to over tcp to Unity
    def send_config(self):

        #print("GridSender::send_config()")

        #Reads configurations of the json file
        with open(self.cfg_file_path) as f:
            try:
                self.configurations = json.load(f)
                #check if the resolution's width and height are integers
                height = self.configurations["resolution"][0]
                width = self.configurations["resolution"][1]

                if not isinstance(width, int) and width > 0:
                    rospy.logerr(f"GridSender: ERROR: The width configuration should be a integer greater than 0.")
                    return
                    
                if not isinstance(height, int) and height > 0:
                    rospy.logerr(f"GridSender: ERROR: The height configuration should be a integer greater than 0.")
                    return
                    
            except json.decoder.JSONDecodeError:
                rospy.logerr(f"GridSender: ERROR: {self.cfg_file_path} is not a properly formated json file.")
                return

        #set tcp socket information
        serverSocket = (self.ip_address, self.tcp_port)

        # Create a tcp socket at client side
        TCPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        connected = False
        try:
            #set timeout period (sec)
            timeout = 5   
            TCPClientSocket.settimeout(timeout)
            #connect to Unity server on Oculus Go
            TCPClientSocket.connect(serverSocket)
            connected = True

            #print(f"GridSender: Connected to {self.ip_address}:{self.tcp_port}")

        except socket.timeout:
            rospy.logerr(f"GridSender: ERROR: Connection timed out after {timeout} seconds...")

        if connected:
            try:
                #print(f"GridSender: sending configuration:")
                #print(self.configurations)
                #print("/n")

                #send json to Unity server on Oculus Go
                bytes_sent = TCPClientSocket.send(bytes(json.dumps(self.configurations), 'utf-8'))
                #print(f"  ... {bytes_sent} bytes sent")

            except:
                rospy.logerr(f"GridSender: ERROR unable to send configuration to VR device")

        #close connection
        TCPClientSocket.close()
                

    #sends a "width" by "height" integer array called "grid" over udp to Unity
    def send_grid(self, grid):

        #read with and height from the json dictionary
        height = self.configurations["resolution"][0]
        width = self.configurations["resolution"][1]

        #check if grid is the right size
        if len(grid) != width * height:
            rospy.logerr(f"ERROR: Sent integer array has size of {len(grid)}. Must have an array of size {width}x{height}={width*height}, according to {self.cfg_file_path}.")
        
        #turn the integer array into an array of bytes
        byteArray = bytearray(grid)
        
        # # Debug
        # self.grid_counter = self.grid_counter + 1
        # if self.grid_counter % 10 == 0:
        #     print(f"send_grid {self.grid_counter}: {width} x {height}  (size {len(byteArray)} bytes)")

        # # Create a UDP socket at client side
        # UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)

        # Send byte array to server using created UDP socket
        serverAddressPort = (self.ip_address, self.udp_port)        
        self.UDPClientSocket.sendto(byteArray, serverAddressPort)


    #sends a test "width" by "height" integer array over udp to Unity for a specified duration
    def send_test_grid(self, duration, grid_type='checkerboard'):
        """
        type: 'checkerboard' or 'grid_wave'
        """
    
        #send configuration first
        self.send_config()
        
        #create server address port
        serverAddressPort  = (self.ip_address, self.udp_port)
    
        #create a UDP socket at client side
        UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)

        #------------create sample pattern wave pattern------------
        height = self.configurations["resolution"][0]
        width = self.configurations["resolution"][1]
        
        #set beginning time for pattern to start
        t = time.time()
        t_prev = time.time()
        
        print("Sending Test Grid")
        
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
            
            # convert pattern into a byte array
            byteArray = bytearray(buffer)
            
            # send grid to server using created UDP socket
            UDPClientSocket.sendto(byteArray, serverAddressPort)
            
            # sleep for a short duration
            time.sleep(0.05)
    