#!/usr/bin/env python

# ROS Imports
import rospy

# Custom Imports
from core.msg import HapticPattern as HapticPatternMsg
from core.msg import HapticStop as HapticStopMsg
from haptic_device.HapticDevice import HapticDevice
from haptic_device.HapticPattern import HapticPattern



################################################################################
# 1. receives HapticPattern messages from "/feedback/haptic" ROS topic
# 2. send haptic patterns to haptic device
################################################################################
class HapticNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('haptic_node', anonymous=True)

        haptic_actuation_state_topic = '/haptic_device/haptic_actuation_state'

        # Create Haptic Device
        try:
            self.device = HapticDevice(haptic_actuation_state_topic)
            #self.device.single_pulse_all_tactors()
        except:
            rospy.logerr("HapticNode: connect to haptic device failed, terminating haptic node")
            return

        # Subscribers
        rospy.Subscriber("/feedback/haptic", HapticPatternMsg, self.haptic_callback, queue_size=1)
        rospy.Subscriber("/feedback/haptic_stop", HapticStopMsg, self.haptic_stop_callback, queue_size=1)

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
                rospy.logerr("HapticFeedback: cannot connect to haptic device, returning from haptic callback")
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

    def haptic_stop_callback(self, msg):
        self.device.stop_all_tactors()

# main function
if __name__ == '__main__':
    
    hn = HapticNode()