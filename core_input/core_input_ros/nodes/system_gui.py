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
sys.path.insert(0, os.path.dirname(__file__) + "/../../..")
from gui_hst.system_gui import SystemGUI

################################################################################
# ROS app behind GUI for resizing OpenCV window for argus
################################################################################
class SystemGUIROS:
    # Initializer
    def __init__(self):

        # Initialize Node
        rospy.init_node('system_gui', anonymous=True, disable_signals=True)

        # OpenCV Bridge
        self.bridge = CvBridge()

        # Q Application
        App = QApplication(sys.argv) 

        # Create the GUI
        self.gui = SystemGUI() 

        # Publishers
        xoff_topic = rospy.get_param('~xoff_topic', "xoff_topic")
        yoff_topic = rospy.get_param('~yoff_topic', "yoff_topic")
        width_topic = rospy.get_param('~width_topic', "width_topic")
        height_topic = rospy.get_param('~height_topic', "height_topic")
        self.pub_xoff = rospy.Publisher(xoff_topic, Int32, queue_size=1)
        self.pub_yoff = rospy.Publisher(yoff_topic, Int32, queue_size=1)
        self.pub_width = rospy.Publisher(width_topic, Int32, queue_size=1)
        self.pub_height = rospy.Publisher(height_topic, Int32, queue_size=1)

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

    # Thread for ROS publishers
    def publish(self, stop):

        # Set initial width, height, rotation, and rate
        xoff = self.gui.getXoff()
        yoff = self.gui.getYoff()
        width = self.gui.getWidth()
        height = self.gui.getHeight()
        r = rospy.Rate(20)

        # Publisher loop
        while not rospy.is_shutdown():

            # Get new width, height, and rotation
            # If updated, publish update
            new_xoff = self.gui.getXoff()
            new_yoff = self.gui.getYoff()
            new_width = self.gui.getWidth()
            new_height = self.gui.getHeight()
            if new_xoff != width:
                xoff = new_xoff
                self.pub_xoff.publish(Int32(xoff))
            if new_yoff != width:
                yoff = new_yoff
                self.pub_yoff.publish(Int32(yoff))
            if new_width != width:
                width = new_width
                self.pub_width.publish(Int32(width))
            if new_height != height:
                height = new_height
                self.pub_height.publish(Int32(height))

            # Sleep
            r.sleep()

            # End loop if stop function is called
            if stop(): 
                break


# Main function
if __name__ == '__main__':
    try:
        gui = SystemGUIROS()
    except rospy.ROSInterruptException:
        pass