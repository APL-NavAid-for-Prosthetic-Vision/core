#!/usr/bin/env python

# ROS Imports
import rospy
from std_msgs.msg import Empty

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

        # Create and Connect to Haptic Device
        self.device = HapticDevice()

        # Subscribers
        rospy.Subscriber("/feedback/haptic", HapticPatternMsg, self.haptic_callback, queue_size=1)
        rospy.Subscriber("/feedback/haptic_stop", HapticStopMsg, self.haptic_stop_callback, queue_size=1)


    def haptic_callback(self, msg: HapticPatternMsg):

        if not self.device.initialized:
            return

        # build haptic pattern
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

        # build haptic pattern
        try:
            pattern.playPattern(self.device)
        except OSError as e:
            rospy.logerr("Play haptic pattern failed with error: {e}")


    def haptic_stop_callback(self, msg):
        self.device.stop_all_tactors()


    def on_shutdown(self):
        # deactivate all tactor output to ensure a tactor isn't stuck receiving power
        self.device.stop_all_tactors()


# main function
if __name__ == '__main__':
    
    hn = HapticNode()

    # keep node alive
    rospy.spin()

    # deactivate haptics before shutdown
    hn.device.stop_all_tactors()
