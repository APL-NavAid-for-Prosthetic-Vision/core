#!/usr/bin/env python

# Python Imports
import os
import sys
import numpy as np

# ROS Imports
import rospy
from std_msgs.msg import UInt8
from std_msgs.msg import Bool

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../../../')
sys.path.insert(0, src_dir)
from haptic.HapticDevice import HapticDevice


################################################################################
# ROS wrapper for haptic device
################################################################################
class HapticsNode:


    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('haptics_interface', anonymous=True)

        # Create Haptic Device
        self.device = HapticDevice()

        # Subscribers
        rospy.Subscriber("/haptics_interface/set_tactors_mask", UInt8, self.set_tactors_mask_callback)
        rospy.Subscriber("/haptics_interface/set_realtime_value", UInt8, self.set_realtime_value_callback)
        rospy.Subscriber("/haptics_interface/single_pulse_all_tactors", Bool, self.single_pulse_all_tactors_callback)

        # Keep python alive
        rospy.spin()


    # Set Tactors Mask
    def set_tactors_mask_callback(self, msg):

        self.device.set_tactors_mask(msg.data)


    # Set Realtime Value
    def set_realtime_value_callback(self, msg):

        if (msg.data > 127):
            print("Warning: Haptic Realtime Value Invalid: " + str(msg.data) + ">127")
            return

        self.device.set_tactors_mask(msg.data)


    # Single Pulse All Tactors
    def single_pulse_all_tactors_callback(self, msg):

        if msg.data:
            self.device.single_pulse_all_tactors(msg.data)


# main function
if __name__ == '__main__':
    
    haptics = HapticsNode()
