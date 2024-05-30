import os
from core.src.core.GridSender import GridSender

import time
import math

if __name__ == "__main__":

    print("vr_test.py has not been updated for compatibility with refactor VRNode")

    # oculus_ip_address = "192.168.3.103"
    # tcp_port = 11000    #tcp port that will be used to send configurations
    # udp_port = 9997     #udp port that will be used to stream images
    # json_file_path = os.path.join(os.path.dirname(__file__), '../cfg/vr_cfg.json')  # path to cfg file for vr device

    # # initialize grid sender
    # grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
    
    # # send a mathematically generated stream of test images to the VR
    # #grid_sender.send_test_grid(duration=99999, grid_type = 'checkerboard')
    # #grid_sender.send_test_grid(duration=99999, grid_type = 'grid_wave')
    
    # # confirm/wait for connection to VR 
    # connected = False
    # while not connected:
    #     try:
    #         grid_sender.send_config()
    #     except OSError:
    #         print("Failed to send VR configuration to Oculus. \nMaybe it isn't ON or isn't connected.")
    #         # attempt connection again periodically
    #         time.sleep(1.0)
    #     else:
    #         connected = True

    # loop_count = 1
    # while True:

    #     print(f"loop count {loop_count}")

    #     duration = 10
    #     grid_type='checkerboard'

    #     #send configuration first
    #     grid_sender.send_config()
        
    #     #create server address port
    #     #serverAddressPort  = (grid_sender.ip_address, grid_sender.udp_port)

    #     #create a UDP socket at client side
    #     #UDPClientSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)

    #     # #------------create sample pattern wave pattern------------
    #     # height = self.configurations["resolution"][0]
    #     # width = self.configurations["resolution"][1]


    #     height = 10
    #     width = 18
        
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

    #         grid_sender.send_grid(buffer)

    #         # # convert pattern into a byte array
    #         # byteArray = bytearray(buffer)
    #         # # send grid to server using created UDP socket
    #         # UDPClientSocket.sendto(byteArray, serverAddressPort)
            
    #         # sleep for a short duration
    #         time.sleep(0.05)
