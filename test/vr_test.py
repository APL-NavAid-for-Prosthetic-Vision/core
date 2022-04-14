import os
from core.vr import GridSender

if __name__ == "__main__":

    oculus_ip_address = "192.168.3.103"
    tcp_port = 11000    #tcp port that will be used to send configurations
    udp_port = 9997     #udp port that will be used to stream images
    json_file_path = os.path.join(os.path.dirname(__file__), '../cfg/vr_cfg.json')  # path to cfg file for vr device

    # initialize grid sender
    grid_sender = GridSender(oculus_ip_address , tcp_port, udp_port, json_file_path)
    
    # send a mathematically generated stream of test images to the VR
    grid_sender.send_test_grid(duration=99999, grid_type = 'checkerboard')
    #grid_sender.send_test_grid(duration=99999, grid_type = 'grid_wave')