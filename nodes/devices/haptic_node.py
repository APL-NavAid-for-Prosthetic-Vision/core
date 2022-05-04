#!/usr/bin/env python

import os, sys

# ROS Imports
import rospy

# Custom Imports
from core.msg import HapticPattern as HapticPatternMsg
src_dir = os.path.join(os.path.dirname(__file__), '../../../')
sys.path.insert(0, src_dir)
from haptic.HapticDevice import HapticDevice
from haptic.HapticPattern import HapticPattern


################################################################################
# 1. receives HapticPattern messages from "/feedback/haptic" ROS topic
# 2. send haptic patterns to haptic device
################################################################################
class HapticNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('haptic_node', anonymous=True)

        # Create Haptic Device
        try:
            self.device = HapticDevice()
            #self.device.single_pulse_all_tactors()
        except:
            rospy.logerr("HapticNode: connect to haptic device failed")
            return

        # Subscribers
        rospy.Subscriber("/feedback/haptic", HapticPatternMsg, self.haptic_callback, queue_size=1)

        # Keep python alive
        rospy.spin()


    def haptic_callback(self, msg: HapticPatternMsg):

        if not self.device.initialized:
            # attempt to connect to device
            try:
                self.device.connect_device()
            except:
                rospy.logerr("HapticNode: connect to haptic device failed")
                return

            # check that connection succeeded following attempt to conenct
            if not self.device.initialized:
                rospy.logerr("HapticFeedback: cannot connect to haptic device")
                return

        tactorIndexes = []
        startTimes = []
        endTimes = []
        intensities = []
        for actuation in msg.actuations:
            tactorIndexes.append(actuation.tactorIndex)
            startTimes.append(actuation.startTime)
            endTimes.append(actuation.endTime)
            intensities.append(actuation.intensity)

        pattern = HapticPattern()
        pattern.addActuations(tactorIndexes, startTimes, endTimes, intensities)
        pattern.playPattern(self.device)


# main function
if __name__ == '__main__':
    
    hn = HapticNode()