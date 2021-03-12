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

# ROS Imports
import rospy
from std_msgs.msg import String
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/..")
from src.gui import CoreGUI

################################################################################
# App behind GUI
################################################################################
class GUI:

    # Initializer
    def __init__(self):

        # Initialize Node
        rospy.init_node('gui', anonymous=True)

        # OpenCV
        self.bridge = CvBridge()

        # Q Application
        App = QApplication(sys.argv) 

        # create the instance of our Window 
        self.gui = CoreGUI() 

        # Publisher
        img_out_topic = rospy.get_param('~img_out_topic', "img_out_topic")
        self.pub = rospy.Publisher(img_out_topic, Image, queue_size=1)

        # Subscriber
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")
        rospy.Subscriber(img_in_topic, Image, self.callback)

        # Launch publisher thread
        t = threading.Thread(target=self.publish)
        t.daemon = True
        t.start()

        # start the app 
        sys.exit(App.exec()) 


    def callback(self, msg):

        grid = self.bridge.imgmsg_to_cv2(msg, desired_encoding='mono8') 
        self.gui.stim_vis.setImg(grid)


    def publish(self):

        r = rospy.Rate(20)
        while not rospy.is_shutdown():
            # print(self.gui.stim_cont.mode())
            # print(self.gui.stim_cont.enabled())
            # print(self.gui.stim_cont.frequency())

            r = rospy.Rate(self.gui.stim_cont.frequency())

            grid = self.gui.output_grid()
            if isinstance(grid, list):
                for element in grid:
                    output = element["frame_grid"] * 8
                    msg = self.bridge.cv2_to_imgmsg(output.astype(np.uint8), encoding='mono8')
                    self.pub.publish(msg)  
                    r.sleep()
                self.gui.done_playing()
            else:
                grid = np.copy(grid * 8)              
                msg = self.bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
                self.pub.publish(msg)      

            # Sleep
            r.sleep()
        



# Main function
if __name__ == '__main__':
    try:
        gui = GUI()
    except rospy.ROSInterruptException:
        pass