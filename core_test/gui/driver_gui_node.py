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
# custom modules
sys.path.insert(0, "../" + os.path.dirname(__file__))
sys.path.insert(0, "../../../")
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/..")
from driver_window import CoreWindow


################################################################################
# Non-ROS App behind GUI
################################################################################
class GUI:


    # Initializer
    def __init__(self):


        self.cv_bridge = CvBridge()
        rospy.init_node('driver_gui_node', anonymous=False)
        
        #update period in seconds
        self.current_time = time.time()
        self.landmarks_update_period = 1 
        

        # Q Application
        App = QApplication(sys.argv) 

        
        # create the instance of our Window 
        self.window = CoreWindow()

        #self.core_gui = CoreGUI()
        self.curr_img = np.ones((6, 10)) * 248

        # ROS subscribers
        rospy.Subscriber("/user_feedback_node/visual", Image, self.vis_callback)
        
        self.selected_landarks_service = rospy.Service('/rtabmap/selected_landmarks', SelectedLandmarks, self.handle_selected_landmarks_request)
        # Launch thread
        stop_thread = False
        t = threading.Thread(target=self.thread, args =(lambda : stop_thread, ))
        t.daemon = True
        t.start()

        # start the app 
        App.exec()

       
        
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
            
           
            if self.window.experiment_tab.stim_cont.getOverride():
                grid = self.window.experiment_tab.getGrid() 
                grid = np.copy(grid * 8)   
            else:
                grid = self.curr_img
                

            if time.time() - self.current_time > self.landmarks_update_period:
                self.current_time = time.time()
                self.window.experiment_tab.landmark_win.update_landmarks()
            
            
            # Set grid in experiment_tab visualizer
            # self.window.experiment_tab.stim_vis.setImg(grid)

            self.window.experiment_tab.stim_vis.setImg(grid)

            # Confirm grid was received
            # self.window.experiment_tab.confirmGotGrid()
            #self.experiment_tab.confirmGotGrid()

            # Sleep
            time.sleep(r)

            # End loop if stop function is called
            if stop(): 
                break
    
    def handle_selected_landmarks_request(self, req):
        landmarks_res = SelectedLandmarksResponse()
        landmarks_res.landmarks = self.window.experiment_tab.landmark_win.get_selected_landmarks()
        return landmarks_res

    def vis_callback(self, msg):

        self.curr_img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        
        



# Main function
if __name__ == '__main__':
    gui = GUI()
    
