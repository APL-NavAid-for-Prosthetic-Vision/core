#!/usr/bin/env python

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# Python Imports
import sys
import os
import threading
import numpy as np
import time

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/..")
from driver_gui import CoreGUI, CoreWindow


################################################################################
# Non-ROS App behind GUI
################################################################################
class GUI:


    # Initializer
    def __init__(self):


        self.cv_bridge = CvBridge()
        rospy.init_node('driver_gui_node', anonymous=False)

        # ROS subscribers
        

        # Q Application
        App = QApplication(sys.argv) 

        # create the instance of our Window 
        #self.window = CoreWindow() 
        self.core_gui = CoreGUI()
        self.curr_img = np.ones((6, 10)) * 248

        # Launch thread
        stop_thread = False
        t = threading.Thread(target=self.thread, args =(lambda : stop_thread, ))
        t.daemon = True
        t.start()

        # start the app 
        App.exec()

        rospy.Subscriber("/user_feedback_node/visual", Image, self.vis_callback)
        
        # End thread
        stop_thread = True
        t.join()


    def thread(self, stop):

        # Set initial rate
        r = 1.0 / 20.0

        # Loop
        while True:

            # Update frequency
            # r = 1.0 / self.window.gui.stim_cont.getFrequency()
            #r = 1.0 / self.window.gui.stim_cont.getFrequency()
            
    
            # Get grid from gui
            #grid = self.core_gui.getGrid()
            
            if self.core_gui.stim_cont.getOverride():
                grid = self.core_gui.getGrid() 
                grid = np.copy(grid * 8)   
            else:
                continue


            print(grid)
            print(type(grid))
            # Set grid in gui visualizer
            # self.window.gui.stim_vis.setImg(grid)

            self.core_gui.stim_vis.setImg(grid)

            # Confirm grid was received
            # self.window.gui.confirmGotGrid()
            #self.gui.confirmGotGrid()

            # Sleep
            time.sleep(r)

            # End loop if stop function is called
            if stop(): 
                break
    
    def vis_callback(self, msg):
        if not self.core_gui.stim_cont.getOverride():
            self.core_gui.stim_vis.setImg(self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough"))
        
        



# Main function
if __name__ == '__main__':
    gui = GUI()