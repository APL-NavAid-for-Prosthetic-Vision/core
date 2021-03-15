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
from std_msgs.msg import Int32
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/..")
from src.gui import CoreGUI

################################################################################
# ROS app behind GUI
################################################################################
class GUI:
    # Initializer
    def __init__(self):

        # Initialize Node
        rospy.init_node('gui', anonymous=True, disable_signals=True)

        # OpenCV Bridge
        self.bridge = CvBridge()

        # Q Application
        App = QApplication(sys.argv) 

        # Create the GUI
        self.gui = CoreGUI() 

        # Publishers
        img_out_topic = rospy.get_param('~img_out_topic', "img_out_topic")
        self.pub = rospy.Publisher(img_out_topic, Image, queue_size=1)
        self.pub_width = rospy.Publisher("gui/width", Int32, queue_size=1)
        self.pub_height = rospy.Publisher("gui/height", Int32, queue_size=1)
        self.pub_rotation = rospy.Publisher("gui/rotation", Int32, queue_size=1)

        # Subscriber
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic")
        rospy.Subscriber(img_in_topic, Image, self.callback)

        # Launch publisher thread
        stop_thread = False
        t = threading.Thread(target=self.publish, args =(lambda : stop_thread, ))
        t.daemon = True
        t.start()

        # Start the app (has internal loop)
        App.exec()

        # End thread
        stop_thread = True
        t.join()


    # Image callback
    def callback(self, msg):

        # convert to cv image
        grid = self.bridge.imgmsg_to_cv2(msg, desired_encoding='mono8') 

        # send to GUI
        self.gui.stim_vis.setImg(grid)


    # Thread for ROS publishers
    def publish(self, stop):

        # Set initial width, height, rotation, and rate
        width = self.gui.getWidth()
        height = self.gui.getHeight()
        rotation = self.gui.getRotation()
        r = rospy.Rate(20)

        # Publisher loop
        while not rospy.is_shutdown():

            # Get new width, height, and rotation
            # If updated, publish update
            new_width = self.gui.getWidth()
            new_height = self.gui.getHeight()
            new_rotation = self.gui.getRotation()
            if new_width != width:
                width = new_width
                self.pub_width.publish(Int32(width))
            if new_height != height:
                height = new_height
                self.pub_height.publish(Int32(height))
            if new_rotation != rotation:
                rotation = new_rotation
                self.pub_rotation.publish(Int32(rotation))

            # Update frequency
            r = rospy.Rate(self.gui.stim_cont.getFrequency())

            ### Output grid
            grid = self.gui.getGrid()
            # If the grid is a list
            if isinstance(grid, list):
                # Publish each element
                for element in grid:
                    output = element["frame_grid"] * 8
                    msg = self.bridge.cv2_to_imgmsg(output.astype(np.uint8), encoding='mono8')
                    self.pub.publish(msg)  
                    r.sleep()
                self.gui.done_playing()
            # Otherwise, publish grid
            else:
                grid = np.copy(grid * 8)              
                msg = self.bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
                self.pub.publish(msg)      

            # Sleep
            r.sleep()

            # End loop if stop function is called
            if stop(): 
                break


# Main function
if __name__ == '__main__':
    try:
        gui = GUI()
    except rospy.ROSInterruptException:
        pass